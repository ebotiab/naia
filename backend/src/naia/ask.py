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

GitHub not answering is a doubt too, not a "no": the issue may have been made.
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
from .github import GitHubProblem, GitHubTimeout, Runner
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
_PLAN_SAYS = "The owner wants to see the plan and approve it before any code"


class Asked(BaseModel):
    """What came of a request."""

    #: The task his words became.
    issue: Link
    #: The session that took it; None when it did not start.
    launched: Launched | None
    #: Why no session is known to have started, as one plain sentence; None when one did. The
    #: task is on the board either way, and its card says what can be done.
    problem: str | None


async def ask_claude(
    project: Project,
    text: str,
    *,
    plan: bool = False,
    run: Runner,
    fire: Fire,
    log: ActionLog,
    clock: Callable[[], datetime],
) -> Asked:
    """Make a task of the owner's words and start a session on it.

    With `plan`, the task also says that he wants to see the plan first: its session writes what
    it intends to build and waits for his approval (the project's `propose-a-plan` skill).
    """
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

    doubt = ActionProblem(
        502,
        "NaIA cannot tell whether the task was made. Look at the board before sending it again.",
    )
    wanted = [project.labels.approved, project.labels.request]
    try:
        await _ensure_label(project, run, project.labels.request, _LABEL_SAYS)
        if plan:
            wanted.append(project.labels.plan)
            await _ensure_label(project, run, project.labels.plan, _PLAN_SAYS)
        answer = await run(
            [
                "api",
                f"repos/{project.repo}/issues",
                # -f, never -F: his words are text, whatever they look like ("@file", "true").
                "-f",
                f"title={_title(text)}",
                "-f",
                f"body={text}",
                *(part for label in wanted for part in ("-f", f"labels[]={label}")),
            ]
        )
    except GitHubTimeout:
        # Asked and not answered: the issue may exist. A doubt is never sent again by itself.
        log.finish(action, "unknown", {"problem": "no answer"}, clock())
        raise doubt from None
    except GitHubProblem as problem:
        log.finish(action, "failed", {"problem": str(problem)}, clock())
        raise ActionProblem(502, f"GitHub did not take the request. {problem}") from problem
    except Exception as error:
        # Nothing foreseen: the row must not stay `started`, and what happened is not known.
        log.finish(action, "unknown", {"problem": type(error).__name__}, clock())
        raise doubt from error
    made = _made(answer)
    if made is None:
        log.finish(action, "unknown", {}, clock())
        raise doubt
    number, labels = made
    # The address is built here, not taken from the answer: it is shown as a link.
    issue = Link(number=number, url=f"https://github.com/{project.repo}/issues/{number}")
    log.finish(action, "done", {"issue": str(number)}, clock())

    if project.labels.approved.casefold() not in labels:
        # GitHub drops labels from someone who may not set them. Unlabelled, the issue is an
        # idea and not his go-ahead: no session is started on it.
        return Asked(
            issue=issue,
            launched=None,
            problem=(
                f'GitHub made the task without the label "{project.labels.approved}",'
                " so no session was started. Check that your GitHub login may label issues"
                " in this repository."
            ),
        )
    if plan and project.labels.plan.casefold() not in labels:
        # He asked to see the plan first. A session on an issue that does not say so would
        # write code he has not seen planned.
        return Asked(
            issue=issue,
            launched=None,
            problem=(
                f'GitHub made the task without the label "{project.labels.plan}", which makes'
                " the session show you its plan first, so no session was started. Add the"
                " label to the task on GitHub, then launch it from the board."
            ),
        )
    try:
        launched = await fire(number)
    except ActionProblem as problem:
        return Asked(issue=issue, launched=None, problem=problem.message)
    return Asked(issue=issue, launched=launched, problem=None)


async def _ensure_label(project: Project, run: Runner, name: str, says: str) -> None:
    """Make that label when the repository lacks it. Best effort: the issue decides."""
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
                    f"description={says}",
                ]
            )
        except GitHubProblem:
            return


def _title(text: str) -> str:
    """His first line, with its spaces tidied, cut to fit a title."""
    first = next((line for line in text.splitlines() if line.strip()), text)
    tidy = " ".join(first.split())
    return tidy if len(tidy) <= TITLE else tidy[: TITLE - 1].rstrip() + "…"


def _made(answer: str) -> tuple[int, set[str]] | None:
    """The issue GitHub says it made: its number and its labels, lowercased. None when the answer is not one."""
    try:
        body = json.loads(answer)
        number = body["number"]
        labels = {str(label["name"]).casefold() for label in body.get("labels", [])}
    except ValueError, TypeError, KeyError, AttributeError:
        return None
    if not isinstance(number, int) or isinstance(number, bool) or number <= 0:
        return None
    return number, labels
