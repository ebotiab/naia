"""The owner answers the question of a session that parked its task.

His answer is written on the issue, as a comment of his that names the question, and then the
session is told to read it there (tell.py). The answer lives where the task lives: if the session
cannot be told, or is gone, what he decided is not lost, and he can have it told again.

NaIA looks at GitHub again before writing: the task still waits, the question is the one he read,
word for word (a comment can be edited and keep its number: "yes" must answer what he saw), and
he has not answered it. The comment is written once: an answer NaIA cannot read back is a doubt,
never sent again by itself. The next look at GitHub settles it.

A session comments with his login, so an answer found on the issue may be a session's and not
his. GitHub's REST API tells them apart (a session's comment is made through the Claude app):
`is_his_answer` asks it, before NaIA says "you answered" or tells a session "the owner answered".
"""

import json
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta

from pydantic import BaseModel

from .actions import ActionLog, Told
from .approve import ActionProblem
from .github import GitHubProblem, GitHubTimeout, Runner, Snapshot
from .projects import Project
from .questions import OWNER, Asked, Kind, answer_mark, answers, latest_question

#: Tells the session that asked: (question, the answer's comment, the session in the question,
#: and whether it is a question or a plan).
Tell = Callable[[int, int, str | None, Kind], Awaitable[Told]]

#: An answer to the same question still being sent after this long was cut short: GitHub decides.
SAME_FOR = timedelta(minutes=2)

_NOT_WAITING = "This task is not waiting for an answer any more."


class Replied(BaseModel):
    """What came of an answer."""

    #: Where his answer is, on GitHub.
    comment: str
    #: What came of telling the session. His answer is on the issue whatever this says.
    told: Told


#: An approval said again in words, for someone reading the issue on GitHub. It decides nothing:
#: the approval is the word in the answer's mark (`answer_mark`), which only NaIA writes.
APPROVED = "**Approved**"


def compose(question: int, option: str | None, text: str, *, approve: bool = False) -> str:
    """His answer as a comment: which question, his approval or the option he chose, then his own words."""
    parts = [answer_mark(question, approved=approve)]
    if approve:
        parts.append(APPROVED)
    if option:
        # The option's words are the session's: quoted, they must not notify anyone from his
        # account. A zero-width space after "@" keeps GitHub from reading a mention.
        parts.append(f"**{option.replace('@', '@​')}**")
    if text:
        parts.append(text)
    return "\n\n".join(parts)


async def reply_to_question(
    project: Project,
    issue: int,
    question: int,
    seal: str,
    option: str | None,
    text: str,
    *,
    approve: bool = False,
    fetch: Callable[[str], Awaitable[Snapshot]],
    run: Runner,
    tell: Tell,
    log: ActionLog,
    clock: Callable[[], datetime],
) -> Replied:
    """Write the owner's answer to that question on the issue, and tell the session.

    A plan is answered with `approve`, with his words (what to change), or both (approved, with
    a remark); a question with one of its options, his words, or both.
    """
    asked = await _waiting(project, issue, fetch)
    if asked.question.id != question:
        raise ActionProblem(
            409, "The session asked something else since. Look at its new question."
        )
    options = {known.label for known in asked.question.options}
    if asked.question.seal != seal or (option is not None and option not in options):
        raise ActionProblem(409, "The question changed since you read it. Look at it again.")
    if approve and asked.question.kind != "plan":
        raise ActionProblem(409, "This is a question, not a plan: there is nothing to approve.")
    if asked.question.kind == "plan" and not approve and not text:
        raise ActionProblem(409, "Say what to change in the plan, or approve it.")
    # An answer on the issue that a session wrote is not his: it must not keep him from answering.
    # One that cannot be checked right now is taken as his: better refused than answered twice.
    on_github = asked.answer is not None and (
        await is_his_answer(run, project.repo, asked.answer, question) is not False
    )

    # From the look at the record to the line written in it there is no `await`: two presses at
    # the same moment cannot both pass.
    now = clock()
    earlier = log.latest("reply", project.repo, issue)
    same = earlier is not None and earlier.code == str(question)
    if on_github or (same and earlier is not None and earlier.outcome == "done"):
        raise ActionProblem(409, "You already answered this question.")
    if (
        same
        and earlier is not None
        and earlier.outcome != "failed"
        and now - earlier.started_at < SAME_FOR
    ):
        raise ActionProblem(
            409, "You sent this answer a moment ago. Look at the board before sending it again."
        )
    action = log.start("reply", project.repo, issue, str(question), now)

    doubt = ActionProblem(
        502,
        "NaIA cannot tell whether your answer was written. Look at the board before sending it again.",
    )
    try:
        # -f, never -F: his words are text, whatever they look like ("@file", "true").
        printed = await run(
            [
                "api",
                f"repos/{project.repo}/issues/{issue}/comments",
                "-f",
                f"body={compose(question, option, text, approve=approve)}",
            ]
        )
    except GitHubTimeout:
        log.finish(action, "unknown", {"problem": "no answer"}, clock())
        raise doubt from None
    except GitHubProblem as problem:
        log.finish(action, "failed", {"problem": str(problem)}, clock())
        raise ActionProblem(502, f"GitHub did not take your answer. {problem}") from problem
    except Exception as error:
        # Nothing foreseen: the row must not stay `started`, and what happened is not known.
        log.finish(action, "unknown", {"problem": type(error).__name__}, clock())
        raise doubt from error
    comment = _made(printed)
    if comment is None:
        log.finish(action, "unknown", {}, clock())
        raise doubt
    log.finish(action, "done", {"comment": str(comment)}, clock())

    try:
        told = await tell(question, comment, asked.session, asked.question.kind)
    except ActionProblem:
        # The session was told about this question a moment ago: what came of that is not this
        # answer's to say.
        told = Told(at=now, outcome="unknown")
    return Replied(
        # Built here, not taken from GitHub's answer: it is shown as a link.
        comment=f"https://github.com/{project.repo}/issues/{issue}#issuecomment-{comment}",
        told=told,
    )


async def tell_again(
    project: Project,
    issue: int,
    *,
    fetch: Callable[[str], Awaitable[Snapshot]],
    run: Runner,
    tell: Tell,
    log: ActionLog,
    clock: Callable[[], datetime],
) -> Told:
    """Tell the session once more that its question has the owner's answer.

    NaIA says "the owner answered" only when he did: the answer is read from GitHub by its
    number, and must be his own and not a comment a session wrote with his login.
    """
    asked = await _waiting(project, issue, fetch)
    # The answer NaIA wrote comes first: the issue may hold another, written by a session.
    comment = _recorded(log, project.repo, issue, asked.question.id) or asked.answer
    if comment is None:
        raise ActionProblem(409, "This question has no answer of yours yet.")
    try:
        printed = await run(["api", f"repos/{project.repo}/issues/comments/{comment}"])
    except GitHubProblem as problem:
        raise ActionProblem(502, str(problem)) from problem
    if not _is_his(printed, asked.question.id):
        raise ActionProblem(
            409,
            "The answer on this task was not written by you from NaIA, so no session was told.",
        )
    return await tell(asked.question.id, comment, asked.session, asked.question.kind)


async def is_his_answer(run: Runner, repo: str, comment: int, question: int) -> bool | None:
    """Whether that comment is the owner's own answer to that question; None when GitHub will not say now."""
    try:
        return _is_his(await run(["api", f"repos/{repo}/issues/comments/{comment}"]), question)
    except GitHubProblem:
        return None


async def _waiting(
    project: Project, number: int, fetch: Callable[[str], Awaitable[Snapshot]]
) -> Asked:
    """The question the issue waits on, as GitHub has it now; 409 when it waits on none."""
    try:
        snapshot = await fetch(project.repo)
    except GitHubProblem as error:
        raise ActionProblem(502, str(error)) from error
    issue = next((i for i in snapshot.issues if i.open and i.number == number), None)
    blocked = {label.casefold() for label in project.labels.blocked}
    if issue is None or not blocked & {label.casefold() for label in issue.labels}:
        raise ActionProblem(409, _NOT_WAITING)
    asked = latest_question(issue, project.labels.blocked)
    if asked is None:
        raise ActionProblem(409, _NOT_WAITING)
    return asked


def _recorded(log: ActionLog, repo: str, issue: int, question: int) -> int | None:
    """The answer NaIA wrote to that question, from its record: GitHub may not show it yet."""
    reply = log.latest("reply", repo, issue)
    if reply is None or reply.code != str(question) or reply.outcome != "done":
        return None
    number = reply.detail.get("comment", "")
    return int(number) if number.isascii() and number.isdigit() else None


def _made(printed: str) -> int | None:
    """The number of the comment GitHub says it made; None when the answer names none."""
    try:
        number = json.loads(printed)["id"]
    except ValueError, TypeError, KeyError:
        return None
    if not isinstance(number, int) or isinstance(number, bool) or number <= 0:
        return None
    return number


def _is_his(printed: str, question: int) -> bool:
    """Whether GitHub's own account of a comment says the owner wrote it, as that answer."""
    try:
        comment = json.loads(printed)
        return (
            comment["author_association"] == OWNER
            and comment["performed_via_github_app"] is None
            and answers(str(comment["body"]), question)
        )
    except ValueError, TypeError, KeyError:
        return False
