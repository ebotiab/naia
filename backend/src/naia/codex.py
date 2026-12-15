"""Launching an approved task in Codex cloud, with NaIA's own copy of the Codex command.

    codex exec --cloud --json "<prompt>"

run in a folder whose `origin` is the project's repository, with its input closed. Phase 0
settled how it behaves (`spike/phase-0/results.md`, "Check 9 in detail", and the answers in
`backend/tests/fixtures/codex/`): the first line is `thread.started` with the thread's id, then
`turn.started`, then the task's own messages. After that the process is not needed: ending it
with SIGTERM leaves the task running in the cloud. SIGINT stops the task, so NaIA never sends it.

The command is not documented and changes every week, so NaIA checks its version and its sign-in
before each launch, and reads only what it needs from its output. What the task did afterwards is
read from GitHub, as for Claude.

As with Claude (launch.py), the launch is written down before the command runs and never repeated
by NaIA: a launch whose start NaIA could not see is "unknown", and blocks another for a while.
NaIA runs the command and nothing more: it never reads the copy's sign-in or any token.
"""

import asyncio
import contextlib
import json
import os
import re
import signal
from collections.abc import Awaitable, Callable
from datetime import datetime
from pathlib import Path
from typing import Protocol

from .actions import ActionLog, Launched, Outcome
from .approve import ActionProblem
from .board import derive_tasks
from .github import GitHubProblem, Snapshot
from .launch import LAUNCH_WINDOW
from .projects import Level, Project
from .settings import Settings, get_settings

#: The first version with `codex exec --cloud` (its release notes, 9 December 2026).
OLDEST = (0, 175, 0)
#: The levels Codex is offered for. A demanding task stays with Claude, whose plan he reviews.
LEVELS: frozenset[Level] = frozenset({"light", "standard"})
#: Seconds for the task to start: `thread.started` and then `turn.started`. It took two or three.
START_WITHIN = 60.0
#: Seconds, once the turn started, to see a first sign of work or a refusal: Codex reports a model
#: it does not have just after `turn.started`.
SETTLE_WITHIN = 15.0
#: Seconds the process gets to end after SIGTERM, before SIGKILL.
END_WITHIN = 5.0
#: Seconds for `--version` and `login status`.
CHECK_WITHIN = 20.0
#: The most of Codex's own words that is kept and shown, in characters.
SAID = 200

_THREAD = re.compile(r"^[0-9a-fA-F-]{36}$")
_VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")


class Running(Protocol):
    """The started command, as the launch sees it."""

    async def line(self) -> str | None:
        """The next line it printed; None once it ended."""
        ...

    def signal(self, number: int) -> None: ...

    async def wait(self) -> None:
        """Until it ended."""
        ...


class Cli(Protocol):
    """NaIA's copy of Codex. Tests stand in for it with the answers phase 0 recorded."""

    async def version(self) -> str:
        """What `codex --version` printed. Raises CodexMissing when there is no copy."""
        ...

    async def signed_in(self) -> bool: ...

    async def prepare(self, repo: str) -> None:
        """Make the project's folder ready: nothing is sent."""
        ...

    async def start(self, repo: str, prompt: str) -> Running: ...


class CodexMissing(Exception):
    """NaIA's copy of Codex is not where the settings say."""


def prompt(issue: int, code: str) -> str:
    """What the task is told: the issue's number and the launch's code, nobody's words.

    The claim comes first, with the code, so that the board shows the task taken and a second
    task on the same issue yields. The closing mark ties the pull request to this launch.
    """
    return f"""You are working unattended in this repository for its owner. Your task is issue #{issue}; your launch code is {code}.

1. Before anything else, comment on issue #{issue} with exactly this first line, then a second line saying "Claimed by a Codex cloud task.":
   <!-- naia:claim launch={code} engine=codex -->
2. Read the issue's comments again. If an earlier comment already holds a naia:claim marker with a different launch code, comment "Yielding: already claimed." and stop without changing anything.
3. Otherwise do the issue as AGENTS.md says. Name the branch codex/<short-name>-{issue}, open a pull request into main whose description says "Closes #{issue}", and end that description with:
   <!-- naia: engine=codex launch={code} -->
"""


def version_of(printed: str) -> tuple[int, int, int] | None:
    """`codex-cli 0.177.4` -> (0, 177, 4); None when it says no version."""
    found = _VERSION.search(printed)
    return None if found is None else (int(found[1]), int(found[2]), int(found[3]))


async def launch_codex(
    project: Project,
    issue: int,
    *,
    fetch: Callable[[str], Awaitable[Snapshot]],
    cli: Cli,
    log: ActionLog,
    clock: Callable[[], datetime],
    new_code: Callable[[], str],
) -> Launched:
    """Start a Codex cloud task on the project's issue. Run once, never repeated."""
    if project.codex is None:
        raise ActionProblem(409, "This project is not set up to launch Codex tasks.")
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
    if not offers_codex(project, task.level, _labels(snapshot, issue)):
        raise ActionProblem(
            409, "Codex takes only light and standard tasks: launch this one in Claude."
        )
    await _ready(cli, project.repo)

    # From the look at the record to the line written in it there is no `await`: two presses at
    # the same moment cannot both pass. The record is shared with Claude's launches.
    now = clock()
    earlier = log.latest("launch", project.repo, issue)
    if (
        earlier is not None
        and earlier.outcome != "failed"
        and now - earlier.started_at < LAUNCH_WINDOW
    ):
        raise ActionProblem(
            409, "This task was launched a moment ago. Give the task a few minutes to take it."
        )
    code = new_code()
    action = log.start("launch", project.repo, issue, code, now)

    try:
        running = await cli.start(project.repo, prompt(issue, code))
    except Exception as error:
        # Not started: nothing ran, so nothing can have reached Codex.
        log.finish(action, "failed", {"engine": "codex", "problem": type(error).__name__}, clock())
        raise ActionProblem(502, "NaIA's copy of Codex could not be started.") from None
    outcome: Outcome
    try:
        outcome, thread, said = await _watch(running)
    except Exception as error:
        outcome, thread, said = "unknown", "", type(error).__name__
    finally:
        await _let_go(running)

    detail = {"engine": "codex"} | ({"thread_id": thread} if thread else {})
    if outcome == "done":
        log.finish(action, "done", detail, clock())
        return Launched(at=now, session_url=None, outcome="done")
    log.finish(action, outcome, detail | ({"problem": said} if said else {}), clock())
    if outcome == "failed":
        raise ActionProblem(502, f"Codex did not take the task: {said}")
    raise ActionProblem(
        502,
        "NaIA cannot tell whether the Codex task started. Look at chatgpt.com/codex before launching again.",
    )


def offers_codex(project: Project, level: Level | None, labels: set[str]) -> bool:
    """Whether a ready task may go to Codex: a light or standard one that is neither his own
    request nor one whose plan he asked to see. Those need his answer, which a Codex task
    cannot be told yet."""
    held = {project.labels.request.casefold(), project.labels.plan.casefold()}
    return project.codex is not None and level in LEVELS and not labels & held


def _labels(snapshot: Snapshot, number: int) -> set[str]:
    issue = next((issue for issue in snapshot.issues if issue.number == number), None)
    return set() if issue is None else {label.casefold() for label in issue.labels}


async def _ready(cli: Cli, repo: str) -> None:
    """The copy is there, new enough and signed in, and the project's folder exists. Each "no"
    is one sentence for the owner, and nothing is sent."""
    try:
        printed = await cli.version()
    except CodexMissing:
        raise ActionProblem(
            409,
            "NaIA's copy of Codex is not installed on this Mac: docs/launch/README.md says how.",
        ) from None
    found = version_of(printed)
    if found is None or found < OLDEST:
        raise ActionProblem(
            409,
            "NaIA's copy of Codex is too old to launch cloud tasks: update it as docs/launch/README.md says.",
        )
    if not await cli.signed_in():
        raise ActionProblem(
            409,
            "NaIA's copy of Codex is not signed in: sign it in as docs/launch/README.md says.",
        )
    try:
        await cli.prepare(repo)
    except Exception as error:
        raise ActionProblem(
            409, f"NaIA could not prepare the folder Codex runs in ({type(error).__name__})."
        ) from None


async def _watch(running: Running) -> tuple[Outcome, str, str]:
    """(outcome, thread id, what Codex said) from the first lines the command prints.

    `done` once the turn started and the task shows a first sign of work, or kept quiet without
    refusing; `failed` when Codex refused the turn, which started nothing; `unknown` when the
    start was not seen, or an error came after it.
    """
    loop = asyncio.get_running_loop()
    deadline = loop.time() + START_WITHIN
    thread = ""
    turn = False
    while True:
        try:
            async with asyncio.timeout_at(deadline):
                line = await running.line()
        except TimeoutError:
            return ("done", thread, "") if turn else ("unknown", thread, "no start in time")
        if line is None:
            return "unknown", thread, "the command ended"
        event = _event(line)
        kind = event.get("type")
        if kind == "thread.started":
            found = str(event.get("thread_id", ""))
            thread = found if _THREAD.match(found) else ""
        elif kind == "turn.started" and thread:
            turn = True
            deadline = min(deadline, loop.time() + SETTLE_WITHIN)
        elif kind == "turn.failed":
            return "failed", thread, _said(event.get("error"))
        elif kind == "error":
            return "unknown", thread, _said(event)
        elif turn and isinstance(kind, str) and kind.startswith(("item.", "turn.completed")):
            return "done", thread, ""


def _event(line: str) -> dict[str, object]:
    try:
        event = json.loads(line)
    except ValueError:
        return {}
    return event if isinstance(event, dict) else {}


def _said(error: object) -> str:
    """Codex's own message, cut short. Data, shown as text."""
    message = error.get("message") if isinstance(error, dict) else None
    text = " ".join(str(message or "no reason given").split())
    return text[:SAID]


async def _let_go(running: Running) -> None:
    """End the local process and leave the task running: SIGTERM, then SIGKILL. Never SIGINT."""
    running.signal(signal.SIGTERM)
    try:
        async with asyncio.timeout(END_WITHIN):
            await running.wait()
    except TimeoutError:
        running.signal(signal.SIGKILL)
        await running.wait()


class _Process:
    def __init__(self, process: asyncio.subprocess.Process) -> None:
        if process.stdout is None:
            raise OSError("The command was started without its output.")
        self.process = process
        self.stdout = process.stdout

    async def line(self) -> str | None:
        raw = await self.stdout.readline()
        return raw.decode(errors="replace") if raw else None

    def signal(self, number: int) -> None:
        if self.process.returncode is None:
            with contextlib.suppress(ProcessLookupError):
                self.process.send_signal(number)

    async def wait(self) -> None:
        await self.process.wait()


class LocalCodex:
    """The copy of Codex the settings name, run with its own home."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @property
    def command(self) -> Path:
        return self.settings.codex_cli.expanduser()

    def _environment(self) -> dict[str, str]:
        home = self.settings.codex_home.expanduser()
        home.mkdir(parents=True, exist_ok=True)
        return os.environ | {"CODEX_HOME": str(home)}

    async def _run(self, *arguments: str) -> tuple[int, str]:
        if not self.command.is_file():
            raise CodexMissing
        try:
            process = await asyncio.create_subprocess_exec(
                str(self.command),
                *arguments,
                env=self._environment(),
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
        except FileNotFoundError as error:
            raise CodexMissing from error
        try:
            async with asyncio.timeout(CHECK_WITHIN):
                output, _ = await process.communicate()
        except TimeoutError:
            process.kill()
            await process.wait()
            return -1, ""
        return process.returncode or 0, output.decode(errors="replace")

    async def version(self) -> str:
        _, printed = await self._run("--version")
        return printed

    async def signed_in(self) -> bool:
        returned, _ = await self._run("login", "status")
        return returned == 0

    def folder(self, repo: str) -> Path:
        owner, name = repo.split("/", 1)
        return self.settings.codex_folders.expanduser() / owner / name

    async def prepare(self, repo: str) -> None:
        """A folder with nothing but `git init` and an `origin`: Codex reads the repository from
        it (check 9). Setting the remote with `git config` is the same however often it runs."""
        folder = self.folder(repo)
        folder.mkdir(parents=True, exist_ok=True)
        url = f"https://github.com/{repo}.git"
        for arguments in (
            ("init", "--quiet"),
            ("config", "remote.origin.url", url),
            ("config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*"),
        ):
            process = await asyncio.create_subprocess_exec(
                "git",
                "-C",
                str(folder),
                *arguments,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            if await process.wait() != 0:
                raise OSError(f"git {arguments[0]} failed")

    async def start(self, repo: str, prompt: str) -> Running:
        process = await asyncio.create_subprocess_exec(
            str(self.command),
            "exec",
            "--cloud",
            "--json",
            prompt,
            cwd=self.folder(repo),
            env=self._environment(),
            # A line on its input would be read as more of the prompt.
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            # Every run writes two lines there that mean nothing (fixtures/codex/README.md).
            stderr=asyncio.subprocess.DEVNULL,
        )
        return _Process(process)
