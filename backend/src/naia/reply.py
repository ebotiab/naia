"""The owner answers the question of a session that parked its task.

His answer is written on the issue, as a comment of his that names the question, and then the
session is told to read it there (tell.py). The answer lives where the task lives: if the session
cannot be told, or is gone, what he decided is not lost, and he can have it told again.

NaIA looks at GitHub again before writing: the task still waits, the question is the one he read,
word for word (a comment can be edited and keep its number: "yes" must answer what he saw), and
he has not answered it. The comment is written once: an answer NaIA cannot read back is a doubt,
never sent again by itself. The next look at GitHub settles it.

A review that its session and the reviewer did not settle is answered the same way, with one
more act: "Merge it as it is" passes the change. The pass is a comment of his on the pull
request, naming the commit he was shown; the project's review gate reads it and sets the status
that lets the change merge (docs/review-gate/). Then NaIA merges, as it does for an approval,
writes his answer and tells the session. Each act is recorded; pressing again goes on from the
first one the record does not show done.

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
from .board import derive_tasks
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
#: The same for a review he passed.
PASSED = "**Passed: merge it as it is**"


def pass_comment(head: str) -> str:
    """The owner's pass of one commit, as the comment the review gate reads on the pull request.

    The gate counts it only when the repository's owner wrote it and not through an app. A
    session writes through one, so only NaIA, which writes with his own login, can pass a commit.
    """
    return f"<!-- naia:pass head={head} -->\nPassed by the owner in NaIA: merge it as it is."


def compose(
    question: int, option: str | None, text: str, *, approve: bool = False, word: str = APPROVED
) -> str:
    """His answer as a comment: which question, his approval or the option he chose, then his own words."""
    parts = [answer_mark(question, approved=approve)]
    if approve:
        parts.append(word)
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
    head: str | None = None,
    fetch: Callable[[str], Awaitable[Snapshot]],
    run: Runner,
    tell: Tell,
    log: ActionLog,
    clock: Callable[[], datetime],
) -> Replied:
    """Write the owner's answer to that question on the issue, and tell the session.

    A plan is answered with `approve`, with his words (what to change), or both (approved, with
    a remark); a question with one of its options, his words, or both. A review is answered like
    a plan, and `approve` passes the change at the commit `head`, the one the visor showed, and
    merges it before the answer is written.
    """
    asked, snapshot = await _parked(project, issue, fetch)
    kind = asked.question.kind
    if asked.question.id != question:
        raise ActionProblem(
            409, "The session asked something else since. Look at its new question."
        )
    options = {known.label for known in asked.question.options}
    if asked.question.seal != seal or (option is not None and option not in options):
        raise ActionProblem(409, "The question changed since you read it. Look at it again.")
    if approve and kind == "question":
        raise ActionProblem(409, "This is a question, not a plan: there is nothing to approve.")
    if kind == "plan" and not approve and not text:
        raise ActionProblem(409, "Say what to change in the plan, or approve it.")
    if kind == "review" and not approve and not text:
        raise ActionProblem(409, "Say what to do, or merge it as it is.")
    change = (
        _change(project, snapshot, issue, head, clock()) if approve and kind == "review" else None
    )
    # An answer on the issue that a session wrote is not his: it must not keep him from answering.
    # One that cannot be checked right now is taken as his: better refused than answered twice.
    on_github = asked.answer is not None and (
        await is_his_answer(run, project.repo, asked.answer, question) is not False
    )

    def may_answer() -> datetime:
        """Refuse an answer the record already holds; else the time to write this one down at."""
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
        return now

    if change is not None:
        may_answer()
        await _pass(project, *change, run=run, log=log, clock=clock)
    # From the look at the record to the line written in it there is no `await`: two presses at
    # the same moment cannot both pass.
    now = may_answer()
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
                f"body={compose(question, option, text, approve=approve, word=PASSED if kind == 'review' else APPROVED)}",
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
        told = await tell(question, comment, asked.session, kind)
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


def _change(
    project: Project, snapshot: Snapshot, issue: int, head: str | None, now: datetime
) -> tuple[int, str, bool]:
    """The change he passes: its pull request, its commit, and whether its review already passed.

    The commit is the one the visor showed him. A pull request that moved on since is another
    change, which neither he nor the reviewer has seen.
    """
    if head is None:
        raise ActionProblem(409, "Look at the change again before merging it.")
    task = next(
        (
            task
            for task in derive_tasks(project, snapshot, now)
            if task.issue is not None and task.issue.number == issue
        ),
        None,
    )
    if task is None or task.pull is None:
        raise ActionProblem(409, "This task has no change to merge.")
    if task.head != head:
        raise ActionProblem(
            409, "This change was updated after you looked at it. Look again before merging it."
        )
    reviewed = any(
        check.name == project.review and check.state == "success" for check in task.checks
    )
    return task.pull.number, head, reviewed


async def _pass(
    project: Project,
    pull: int,
    head: str,
    reviewed: bool,
    *,
    run: Runner,
    log: ActionLog,
    clock: Callable[[], datetime],
) -> None:
    """Pass that commit of the pull request for the owner, and merge it.

    Written once: a pass the record holds for this commit is not written again, and one whose
    writing is in doubt is not repeated at once. A commit the reviewer passed meanwhile needs
    none. The merge names the commit, so a push in between is refused by GitHub.
    """
    now = clock()
    earlier = log.latest("pass", project.repo, pull)
    same = earlier if earlier is not None and earlier.code == head else None
    if same is not None and same.outcome == "done":
        return
    if (
        same is not None
        and same.outcome in ("started", "unknown")
        and now - same.started_at < SAME_FOR
    ):
        raise ActionProblem(
            409, "You pressed this a moment ago. Look at the board before pressing it again."
        )
    # No `await` between the look at the record and this line: two presses cannot both write.
    action = log.start("pass", project.repo, pull, head, now)
    detail: dict[str, str] = {}
    if same is not None and same.detail.get("comment"):
        detail["comment"] = same.detail["comment"]
    elif not reviewed:
        doubt = ActionProblem(
            502,
            "NaIA cannot tell whether your pass was written. Look at the board before pressing it again.",
        )
        try:
            printed = await run(
                [
                    "api",
                    f"repos/{project.repo}/issues/{pull}/comments",
                    "-f",
                    f"body={pass_comment(head)}",
                ]
            )
        except GitHubTimeout:
            log.finish(action, "unknown", {"problem": "no answer"}, clock())
            raise doubt from None
        except GitHubProblem as problem:
            log.finish(action, "failed", {"problem": str(problem)}, clock())
            raise ActionProblem(502, f"GitHub did not take your pass. {problem}") from problem
        except Exception as error:
            log.finish(action, "unknown", {"problem": type(error).__name__}, clock())
            raise doubt from error
        comment = _made(printed)
        if comment is None:
            log.finish(action, "unknown", {}, clock())
            raise doubt
        detail["comment"] = str(comment)

    merge = ["pr", "merge", str(pull), "--repo", project.repo, "--squash"]
    pinned = ["--match-head-commit", head]
    try:
        try:
            await run([*merge, "--auto", *pinned])
            detail["merged"] = "when_checks_pass"
        except GitHubProblem:
            # GitHub refuses "merge when ready" once everything is already green: merge now.
            await run([*merge, *pinned])
            detail["merged"] = "now"
    except GitHubProblem as problem:
        log.finish(action, "failed", detail | {"problem": str(problem)}, clock())
        written = "Your pass is written, and " if detail.get("comment") else ""
        raise ActionProblem(
            502, f"{written}GitHub did not merge the change. {problem}"
        ) from problem
    except Exception as error:
        log.finish(action, "failed", detail | {"problem": type(error).__name__}, clock())
        raise
    log.finish(action, "done", detail, clock())


async def _waiting(
    project: Project, number: int, fetch: Callable[[str], Awaitable[Snapshot]]
) -> Asked:
    """The question the issue waits on, as GitHub has it now; 409 when it waits on none."""
    return (await _parked(project, number, fetch))[0]


async def _parked(
    project: Project, number: int, fetch: Callable[[str], Awaitable[Snapshot]]
) -> tuple[Asked, Snapshot]:
    """The question the issue waits on and the repository it was read in; 409 when it waits on none."""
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
    return asked, snapshot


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
