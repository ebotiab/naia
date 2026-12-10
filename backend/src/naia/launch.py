"""Launching an approved task in a Claude cloud session, through the project's routine.

A routine is a saved prompt on claude.ai with an address to fire it and a token for that
address. Both live in the macOS Keychain; NaIA reads them for each launch and keeps neither.
The fire call has no protection against duplicates, so NaIA sends it once: it writes the launch
down first, with a code the session repeats when it claims the issue, and it never sends again
by itself. When no answer comes back, NaIA does not know whether a session exists, and says so.
"""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta

import httpx

from .actions import ActionLog, Launched
from .approve import ActionProblem
from .board import derive_tasks
from .github import GitHubProblem, Snapshot
from .projects import Level, Project

#: Reads one entry of the Keychain: (service, account) -> value.
SecretReader = Callable[[str, str], Awaitable[str]]

#: Where a session's page lives. Another address in the answer is not shown as a link.
CLAUDE = "https://claude.ai/"
#: A launch counts as "just made" for this long: no second one, and the visor shows it.
LAUNCH_WINDOW = timedelta(minutes=30)
#: Seconds the fire call gets. It normally answers in one or two.
TIMEOUT = 30.0

URL_ENTRY = "routine-fire-url"
TOKEN_ENTRY = "routine-fire-token"  # noqa: S105 (the entry's name, not a token)


async def read_keychain(service: str, account: str) -> str:
    """One entry of the owner's login Keychain, through macOS's own `security`."""
    try:
        process = await asyncio.create_subprocess_exec(
            "security",
            "find-generic-password",
            "-s",
            service,
            "-a",
            account,
            "-w",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        output, _ = await process.communicate()
    except OSError as error:
        raise ActionProblem(409, "The macOS Keychain could not be read on this machine.") from error
    if process.returncode != 0:
        raise ActionProblem(409, f'The Keychain has no "{account}" entry for "{service}".')
    return output.decode().strip()


async def launch_claude(
    project: Project,
    issue: int,
    *,
    fetch: Callable[[str], Awaitable[Snapshot]],
    secrets: SecretReader,
    http: httpx.AsyncClient,
    log: ActionLog,
    clock: Callable[[], datetime],
    new_code: Callable[[], str],
) -> Launched:
    """Start a Claude cloud session on the project's issue. One request, never repeated."""
    if project.claude is None:
        raise ActionProblem(409, "This project is not set up to launch Claude sessions.")
    try:
        snapshot = await fetch(project.repo)
    except GitHubProblem as error:
        raise ActionProblem(502, str(error)) from error
    task = next(
        (
            task
            for task in derive_tasks(project, snapshot, clock())
            if task.issue and task.issue.number == issue
        ),
        None,
    )
    if task is None or task.state != "ready":
        raise ActionProblem(409, "This task is not waiting to be started.")
    return await fire_claude(
        project,
        issue,
        level=task.level,
        secrets=secrets,
        http=http,
        log=log,
        clock=clock,
        new_code=new_code,
    )


async def fire_claude(
    project: Project,
    issue: int,
    *,
    level: Level | None = None,
    secrets: SecretReader,
    http: httpx.AsyncClient,
    log: ActionLog,
    clock: Callable[[], datetime],
    new_code: Callable[[], str],
) -> Launched:
    """Fire a routine of the project on an issue the caller knows is waiting to be started.

    `launch_claude` looks at the board first. A request NaIA has just written as an issue
    (ask.py) needs no look: NaIA made it approved a moment ago, and GitHub may not show it yet.

    A routine's model is fixed on claude.ai, so the model a task gets is the routine it starts
    on: the one the project names for the task's `level`, else its main one. A request has no
    level yet and starts on the main one, which is the most capable.
    """
    if project.claude is None:
        raise ActionProblem(409, "This project is not set up to launch Claude sessions.")
    service = project.claude.keychain_for(level)
    url = await secrets(service, URL_ENTRY)
    if not _is_anthropics(url):
        raise ActionProblem(
            409,
            f'The "{URL_ENTRY}" entry for "{service}" is not an address of Anthropic\'s. Nothing was sent.',
        )

    # From the look at the record to the line written in it there is no `await`: two presses at
    # the same moment cannot both pass. The second finds the first one's line.
    now = clock()
    earlier = log.latest("launch", project.repo, issue)
    if (
        earlier is not None
        and earlier.outcome != "failed"
        and now - earlier.started_at < LAUNCH_WINDOW
    ):
        raise ActionProblem(
            409, "This task was launched a moment ago. Give the session a few minutes to take it."
        )
    code = new_code()
    action = log.start("launch", project.repo, issue, code, now)

    doubt = ActionProblem(
        502,
        "NaIA cannot tell whether the session started. Look at claude.ai/code before launching again.",
    )
    try:
        token = await secrets(service, TOKEN_ENTRY)
    except ActionProblem as problem:
        log.finish(action, "failed", {"problem": problem.message, "routine": service}, clock())
        raise
    try:
        answer = await http.post(
            url,
            headers={"Authorization": f"Bearer {token}", "anthropic-version": "2026-10-21"},
            json={"text": f"issue={issue} launch={code}"},
            timeout=TIMEOUT,
        )
    except Exception as error:
        # Sent or not, answered or not: NaIA cannot tell. `from None`: the cause may quote the request.
        log.finish(
            action, "unknown", {"problem": type(error).__name__, "routine": service}, clock()
        )
        raise doubt from None
    if answer.status_code != httpx.codes.OK:
        # Only the number is kept: the body is Anthropic's to word, and is not needed. A 4xx is a
        # clear "no" (wrong token, wrong address): nothing started. Anything else, a gateway's
        # 504 above all, may have reached the routine: a doubtful result is never sent again.
        refused = httpx.codes.is_client_error(answer.status_code)
        log.finish(
            action,
            "failed" if refused else "unknown",
            {"status": str(answer.status_code), "routine": service},
            clock(),
        )
        if refused:
            raise ActionProblem(
                502, f"Claude did not accept the launch (HTTP {answer.status_code})."
            )
        raise doubt

    session_id, session_url = _session(answer)
    detail = {"session_id": session_id, "routine": service} | (
        {"session_url": session_url} if session_url else {}
    )
    log.finish(action, "done", detail, clock())
    return Launched(at=now, session_url=session_url, outcome="done")


def _is_anthropics(address: str) -> bool:
    """Whether the address is Anthropic's API over HTTPS, and nothing but: the token goes there."""
    try:
        url = httpx.URL(address)
    except httpx.InvalidURL, TypeError:
        return False
    return (url.scheme, url.host, url.userinfo) == (
        "https",
        "api.anthropic.com",
        b"",
    ) and url.port in (None, 443)


def _session(answer: httpx.Response) -> tuple[str, str | None]:
    """The session's id and page from the fire answer; the page only when it is Claude's."""
    try:
        body = answer.json()
        session_id, url = (
            str(body.get("claude_code_session_id", "")),
            body.get("claude_code_session_url"),
        )
    except ValueError, AttributeError:
        return "", None
    return session_id, url if isinstance(url, str) and url.startswith(CLAUDE) else None
