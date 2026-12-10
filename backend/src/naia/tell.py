"""Telling a Claude cloud session that the owner answered its question.

The one official way to write to a cloud session with a subscription is Claude Code's own
command, signed in on this Mac:

    claude -p "<message>" --cloud <session id> --output-format json

It prints `{"ok": true, …}` when Claude took the message and `{"ok": false, "error": …}` when it
did not: the session ended, or the owner's permission to write to cloud sessions ran out (it does
so on its own, and only this call can tell).

Given anything that is not a session's id, `--cloud` creates a new session from that text. So an
id is checked here, at the last step before the command, whoever passed it. The message is fixed
text with two numbers: the owner's words stay on the issue, where the session reads them.

As with a launch, the send is written down first and never repeated by NaIA itself.
"""

import asyncio
import json
import shutil
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from pathlib import Path

from .actions import ActionLog, Outcome, Told, ToldOutcome
from .approve import ActionProblem
from .projects import Project
from .questions import Kind, is_session_id
from .settings import get_settings

#: Sends a message to a session and returns what the command printed: (session id, message).
Sender = Callable[[str, str], Awaitable[str]]

#: A task whose session was told this recently is taken to be moving again (overview.py).
TOLD_WINDOW = timedelta(minutes=30)
#: A session told of the same question again within this long is the same press, made twice.
SAME_FOR = timedelta(minutes=1)
#: Seconds the command gets. It normally answers in a few.
TIMEOUT = 60.0
#: The most of the command's own error that is kept, in characters.
ERROR = 200
#: Where Claude Code's installer puts the command; launchd gives the installed NaIA a short PATH.
USUAL_PLACE = Path("~/.local/bin/claude")

#: What each outcome is in the record: a clear "no" can be tried again at once, a doubt cannot.
_RECORDED: dict[ToldOutcome, Outcome] = {
    "delivered": "done",
    "login": "failed",
    "gone": "failed",
    "refused": "failed",
    "no_cli": "failed",
    "no_session": "failed",
    "unknown": "unknown",
}


class CliMissing(Exception):
    """Claude Code's command is not on this Mac where NaIA can find it."""


class CliSilent(Exception):
    """The command did not answer in time, or could not be run: sent or not, NaIA cannot tell."""


def message(issue: int, comment: int, kind: Kind = "question") -> str:
    """What a session is told: where the owner's answer is. Two numbers and nobody's words.

    It names the skill that says what the answer means. To a plan an answer may be "change
    this": a session sent to the wrong skill, or one that forgot its own, would build unapproved.
    """
    if kind == "review":
        return (
            f"The owner answered your review question on issue #{issue}, in comment {comment}. "
            "Follow the get-it-reviewed skill, step 6: check that the comment is his. "
            "If he passed the change, NaIA merges it: take the parked label off and do nothing else."
        )
    if kind == "plan":
        return (
            f"The owner answered your plan on issue #{issue}, in comment {comment}. "
            "Follow the propose-a-plan skill, step 3: check that the comment is his, "
            "and build only if he approved."
        )
    return (
        f"The owner answered your question on issue #{issue}, in comment {comment}. "
        "Follow the ask-the-owner skill: check that the comment is his, then go on."
    )


def judge(printed: str) -> tuple[ToldOutcome, str]:
    """What came of a send, from what the command printed, and its own error cut short."""
    try:
        answer = json.loads(printed)
    except ValueError:
        return "unknown", ""
    if not isinstance(answer, dict) or not isinstance(answer.get("ok"), bool):
        return "unknown", ""
    if answer["ok"]:
        return "delivered", ""
    error = str(answer.get("error") or "")[:ERROR]
    lowered = error.lower()
    if any(sign in lowered for sign in ("expired", "login", "log in", "sign in")):
        return "login", error
    if "archived" in lowered or "not found" in lowered:
        return "gone", error
    return "refused", error


async def send_to_session(session_id: str, text: str) -> str:
    """Run Claude Code's command once and return what it printed, whatever its exit code."""
    if not is_session_id(session_id):
        raise ValueError("Not a Claude cloud session's id: nothing was sent.")
    settings = get_settings()
    folder = settings.tell_folder.expanduser()
    folder.mkdir(parents=True, exist_ok=True)
    try:
        process = await asyncio.create_subprocess_exec(
            str(_command(settings.claude_cli)),
            # No customisation of the owner's or of a project loads: only his login is needed.
            "--safe-mode",
            "-p",
            text,
            "--cloud",
            session_id,
            "--output-format",
            "json",
            cwd=folder,
            # A line on its input would be sent to the session as a message too.
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
    except FileNotFoundError as error:
        raise CliMissing from error
    except OSError as error:
        raise CliSilent from error
    try:
        async with asyncio.timeout(TIMEOUT):
            output, _ = await process.communicate()
    except TimeoutError as error:
        process.kill()
        await process.wait()
        raise CliSilent from error
    return output.decode(errors="replace")


def _command(configured: Path | None) -> Path:
    if configured is not None:
        return configured.expanduser()
    found = shutil.which("claude")
    if found is not None:
        return Path(found)
    usual = USUAL_PLACE.expanduser()
    if usual.is_file():
        return usual
    raise CliMissing


async def tell_session(
    project: Project,
    issue: int,
    question: int,
    comment: int,
    session: str | None,
    *,
    kind: Kind = "question",
    send: Sender,
    log: ActionLog,
    clock: Callable[[], datetime],
) -> Told:
    """Tell the session that asked `question` that the owner's answer is `comment`. Sent once."""
    # From the look at the record to the line written in it there is no `await`: two presses at
    # the same moment cannot both pass.
    now = clock()
    earlier = log.latest("tell", project.repo, issue)
    if (
        earlier is not None
        and earlier.code == str(question)
        and earlier.outcome != "failed"
        and now - earlier.started_at < SAME_FOR
    ):
        raise ActionProblem(
            409, "The session was told a moment ago. Give it a minute before telling it again."
        )
    target = session if session and is_session_id(session) else _launched(log, project.repo, issue)
    action = log.start("tell", project.repo, issue, str(question), now)

    outcome: ToldOutcome
    error = ""
    if target is None:
        outcome = "no_session"
    else:
        try:
            outcome, error = judge(await send(target, message(issue, comment, kind)))
        except CliMissing:
            outcome = "no_cli"
        except Exception:
            # Sent or not, answered or not: NaIA cannot tell, and the line must not stay `started`.
            outcome = "unknown"
    detail = {"told": outcome} | ({"error": error} if error else {})
    log.finish(action, _RECORDED[outcome], detail, clock())
    return Told(at=now, outcome=outcome)


def _launched(log: ActionLog, repo: str, issue: int) -> str | None:
    """The session NaIA itself launched on the issue, when that launch answered with one."""
    launch = log.latest("launch", repo, issue)
    if launch is None or launch.outcome != "done":
        return None
    session = launch.detail.get("session_id", "")
    return session if is_session_id(session) else None
