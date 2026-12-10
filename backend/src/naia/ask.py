"""The owner says what he wants in his own words, and NaIA starts the work.

NaIA writes his words as an issue of the project, whole and unchanged, with two labels: the
project's `approved`, because asking for it himself is his approval, and `request`, which tells
the session that takes it to turn those words into a proper task first (the project's
`take-a-request` skill). Then it fires the project's routine on that issue, as "Launch in Claude"
does. What goes to Claude is the issue's number: his words stay on GitHub, where the session
reads them.

Both acts are written in the record. The issue is made once: the same words sent again within a
moment are refused, and an answer NaIA cannot read is a doubt that it never resolves by sending
again. When the task exists and the session does not start, the task stays on the board, ready,
and he is told why.
"""

import hashlib
import json
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from urllib.parse import quote

from pydantic import BaseModel

from .actions import ActionLog, Launched
from .approve import ActionProblem
from .board import Link
from .github import GitHubProblem, Runner
from .projects import Project

#: Starts a session on that issue of the project (launch.fire_claude, with the rest filled in).
Fire = Callable[[int], Awaitable[Launched]]

#: The most a request may hold, in characters. A request is a paragraph, not a document.
MOST = 10_000
#: The longest title NaIA gives the issue: his first line, cut.
TITLE = 80
#: The same words sent again within this long are the same request, pressed twice.
SAME_FOR = timedelta(minutes=2)

_LABEL_COLOR = "5319e7"
_LABEL_SAYS = "The owner's own words, sent from NaIA: to be turned into a task first"


class Asked(BaseModel):
    """What came of a request."""

    #: The task his words became.
    issue: Link
    #: The session that took it; None when it did not start.
    launched: Launched | None
    #: Why the session did not start, as one plain sentence; None when it did. The task is on the
    #: board either way, with its own "Launch in Claude".
    problem: str | None


async def ask_claude(
    project: Project,
    text: str,
    *,
    run: Runner,
    fire: Fire,
    log: ActionLog,
    clock: Callable[[], datetime],
) -> Asked:
    """Make a task of the owner's words and start a session on it."""
    if project.claude is None:
        raise ActionProblem(409, "This project is not set up to start Claude sessions yet.")

    # From the look at the record to the line written in it there is no `await`: two presses at
    # the same moment cannot both pass.
    now = clock()
    digest = hashlib.sha256(text.encode()).hexdigest()[:16]
    earlier = log.latest("ask", project.repo, 0)
    if (
        earlier is not None
        and earlier.code == digest
        and earlier.outcome != "failed"
        and now - earlier.started_at < SAME_FOR
    ):
        raise ActionProblem(
            409, "You sent this a moment ago. Look at the board before sending it again."
        )
    action = log.start("ask", project.repo, 0, digest, now)

    await _ensure_label(project, run)
    try:
        answer = await run(
            [
                "api",
                f"repos/{project.repo}/issues",
                # -f, never -F: his words are text, whatever they look like ("@file", "true").
                "-f",
                f"title={_title(text)}",
                "-f",
                f"body={text}",
                "-f",
                f"labels[]={project.labels.approved}",
                "-f",
                f"labels[]={project.labels.request}",
            ]
        )
    except GitHubProblem as problem:
        log.finish(action, "failed", {"problem": str(problem)}, clock())
        raise ActionProblem(502, f"GitHub did not take the request. {problem}") from problem
    number = _number(answer)
    if number is None:
        log.finish(action, "unknown", {}, clock())
        raise ActionProblem(
            502,
            "NaIA cannot tell whether the task was made. Look at the board before sending it again.",
        )
    # The address is built here, not taken from the answer: it is shown as a link.
    issue = Link(number=number, url=f"https://github.com/{project.repo}/issues/{number}")
    log.finish(action, "done", {"issue": str(number)}, clock())

    try:
        launched = await fire(number)
    except ActionProblem as problem:
        return Asked(issue=issue, launched=None, problem=problem.message)
    return Asked(issue=issue, launched=launched, problem=None)


async def _ensure_label(project: Project, run: Runner) -> None:
    """Make the `request` label when the repository lacks it. Best effort: the issue decides."""
    name = project.labels.request
    try:
        await run(["api", f"repos/{project.repo}/labels/{quote(name, safe='')}"])
    except GitHubProblem:
        try:
            await run(
                [
                    "api",
                    f"repos/{project.repo}/labels",
                    "-f",
                    f"name={name}",
                    "-f",
                    f"color={_LABEL_COLOR}",
                    "-f",
                    f"description={_LABEL_SAYS}",
                ]
            )
        except GitHubProblem:
            return


def _title(text: str) -> str:
    """His first line, with its spaces tidied, cut to fit a title."""
    first = next((line for line in text.splitlines() if line.strip()), text)
    tidy = " ".join(first.split())
    return tidy if len(tidy) <= TITLE else tidy[: TITLE - 1].rstrip() + "…"


def _number(answer: str) -> int | None:
    """The number of the issue GitHub says it made; None when the answer is not one."""
    try:
        number = json.loads(answer)["number"]
    except ValueError, TypeError, KeyError:
        return None
    return (
        number if isinstance(number, int) and not isinstance(number, bool) and number > 0 else None
    )
