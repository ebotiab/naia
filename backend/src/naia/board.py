"""From a repository's snapshot to tasks, each in one state.

A task is an issue, with the pull request that will close it when there is one, or a pull request
nobody opened an issue for (Dependabot's). Its state is derived from GitHub every time and stored
nowhere, so NaIA is never out of step with it. Everything here is a pure function of its inputs.

| State       | What GitHub shows                                                             |
|-------------|-------------------------------------------------------------------------------|
| idea        | An open issue the owner has not approved                                      |
| ready       | Approved, and nobody took it                                                  |
| in_progress | Approved, and claimed in a comment, assigned, or with an in-progress label    |
| checking    | An open pull request whose checks are running, or just finished               |
| needs_you   | Blocked (its session may ask a question; a change he passed is not blocked:   |
|             | its pull request decides); or green and waiting at the gate;                 |
|             | or not moving for too long                                                    |
| done        | Closed during the last week                                                   |
"""

import re
from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel

from .actions import Launched, Told
from .github import Check, Issue, PullRequest, Snapshot
from .projects import Level, Project
from .questions import Question, latest_question

State = Literal["idea", "ready", "in_progress", "checking", "needs_you", "done"]
#: Why a task needs the owner: a visible change waits at the gate; the agent stopped and asks;
#: he answered its question and the task is still parked; a pull request is not moving; work
#: started and went quiet; the owner approved a change and GitHub did not merge it (the overview
#: sets this one, from NaIA's record).
Reason = Literal["design", "blocked", "unheard", "stuck", "stalled", "unmerged"]
Engine = Literal["claude", "codex"]
Review = Literal["waiting", "problems"]

#: A pull request that stays red, or green and unmerged, this long is not moving by itself.
STUCK_AFTER = timedelta(hours=2)
#: A claimed issue with no pull request and no change for this long: its session probably ended.
STALLED_AFTER = timedelta(hours=6)
#: How long a closed issue stays on the board.
DONE_FOR = timedelta(days=7)


class Link(BaseModel):
    number: int
    url: str


class Parts(BaseModel):
    """How far a request that was split into parts is."""

    done: int
    total: int
    #: The first part of the list: the one the session that split the request does itself.
    first: int


class Task(BaseModel):
    #: "<repo>#<issue>" or, for a pull request with no issue, "<repo>!<pull request>".
    id: str
    #: The project's name, as the visor shows it.
    project: str
    repo: str
    title: str
    state: State
    #: Set exactly when the state is needs_you.
    reason: Reason | None
    #: Which agent works on it, from its branch's prefix. None when a person or a bot does.
    engine: Engine | None
    #: How much model it needs, from its issue's `level:` label; None when it carries none. A
    #: project with a routine per level starts the task on that level's (launch.py).
    level: Level | None = None
    #: His own request, or a task whose plan he asked to see: its session must hear from him
    #: before it builds. Only Claude is told his answers so far, so only Claude is offered it.
    owner_first: bool = False
    issue: Link | None
    pull: Link | None
    #: The commit the pull request stands on; None without one. Approving names this commit.
    head: str | None
    #: A pull request a bot opened by itself, for no issue (a dependency update).
    automatic: bool
    #: The checks of the pull request's last commit; empty without one.
    checks: list[Check]
    updated_at: datetime
    #: For a request of the owner's that a session split into parts (the `take-a-request`
    #: skill): how many of them are done. None for any other task.
    parts: Parts | None = None
    #: Where the review of its pull request stands, from the project's review check: `waiting`
    #: for the reviewer, or it found `problems`. None once it passed, and without a pull request.
    review: Review | None = None
    #: What the reviewer found, in its own titles (github.py); empty when it found nothing.
    findings: list[str] = []
    #: What the session that parked the task asks the owner (questions.py); None when it asked
    #: nothing in the agreed form, and for a task that is not parked.
    question: Question | None = None
    #: The ones below are not GitHub's: the overview adds them from the project and NaIA's record.
    #: Ready, in a project with a routine, and not launched a moment ago.
    can_launch: bool = False
    #: Ready, light or standard, not his request or plan-first, in a project set up for Codex,
    #: and not launched a moment ago (codex.py).
    can_launch_codex: bool = False
    #: The latest launch of this issue, while it is recent.
    launched: Launched | None = None
    #: The latest time the session was told that the owner answered this question.
    told: Told | None = None
    #: The page of the session NaIA launched on this issue, for a task with a question.
    session_url: str | None = None


def derive_tasks(project: Project, snapshot: Snapshot, now: datetime) -> list[Task]:
    """The repository's tasks: what needs the owner first, and in each group the longest wait first."""
    open_issues = {issue.number: issue for issue in snapshot.issues if issue.open}
    pull_of: dict[int, PullRequest] = {}
    alone: list[PullRequest] = []
    for pull in snapshot.pulls:
        number = _issue_of(pull, open_issues)
        if number is None or number in pull_of:
            alone.append(pull)
        else:
            pull_of[number] = pull

    # An issue closed by hand while its pull request is still open is not done: the pull request
    # is the task, and it shows alone.
    still_open = {number for pull in snapshot.pulls for number in pull.closes}
    tasks: list[Task] = []
    for issue in snapshot.issues:
        if not issue.open:
            if issue.number in still_open:
                continue
            if issue.closed_at is not None and now - issue.closed_at <= DONE_FOR:
                tasks.append(_task(project, "done", None, issue, None))
            continue
        labels = {label.casefold() for label in issue.labels}
        pull = pull_of.get(issue.number)
        if labels & {label.casefold() for label in project.labels.blocked}:
            asked = latest_question(issue, project.labels.blocked)
            answered = asked is not None and asked.question.answered_at is not None
            if pull is not None and asked and asked.question.kind == "review" and asked.approved:
                # He passed its change, and NaIA merges it: what is left is the pull request's
                # own way to main, the look he has to approve included, whether or not the
                # session is still there to take the label off. Nothing merges on these words:
                # the review gate asks for his pass on the pull request itself.
                tasks.append(_task(project, *_judge(pull, project, now), issue, pull))
                continue
            task = _task(project, "needs_you", "unheard" if answered else "blocked", issue, pull)
            tasks.append(task.model_copy(update={"question": asked.question}) if asked else task)
        elif pull is not None:
            tasks.append(_task(project, *_judge(pull, project, now), issue, pull))
        elif project.labels.queue.casefold() in labels:
            continue
        elif project.labels.approved.casefold() not in labels:
            parts = _parts(issue.body) if project.labels.request.casefold() in labels else []
            if parts:
                # His own request, split by a session: it took `approved` off because from
                # here the request is the list of its parts. That is work under way, not an idea.
                open_now = {other.number for other in snapshot.issues if other.open}
                closed = {other.number for other in snapshot.issues if not other.open}
                done = sum(
                    part in closed or (not snapshot.truncated and part not in open_now)
                    for part in parts
                )
                split = _task(project, "in_progress", None, issue, None)
                tasks.append(
                    split.model_copy(
                        update={"parts": Parts(done=done, total=len(parts), first=parts[0])}
                    )
                )
            else:
                tasks.append(_task(project, "idea", None, issue, None))
        elif (
            issue.claimed
            or issue.assigned
            or labels & {label.casefold() for label in project.labels.in_progress}
        ):
            quiet = now - issue.updated_at > STALLED_AFTER
            tasks.append(
                _task(
                    project,
                    *(("needs_you", "stalled") if quiet else ("in_progress", None)),
                    issue,
                    None,
                )
            )
        else:
            tasks.append(_task(project, "ready", None, issue, None))
    tasks.extend(_task(project, *_judge(pull, project, now), None, pull) for pull in alone)
    return in_order(tasks)


def in_order(tasks: list[Task]) -> list[Task]:
    """What needs the owner first, and in each group the longest wait first."""
    return sorted(tasks, key=lambda task: (task.state != "needs_you", task.updated_at))


#: Logins that open pull requests by themselves, for no issue.
_BOTS = {"dependabot", "renovate", "github-actions"}


def _is_bot(login: str) -> bool:
    return login in _BOTS or login.endswith("[bot]")


def _issue_of(pull: PullRequest, open_issues: dict[int, Issue]) -> int | None:
    """The open issue a pull request works on: the one GitHub will close, else the one its branch names."""
    for number in pull.closes:
        if number in open_issues:
            return number
    if pull.closes:
        # It says which issue it closes, and that issue is not open: do not guess another.
        return None
    if _is_bot(pull.author):
        # A bot's branch ends in a version ("…/checkout-5"), never in the number of an issue.
        return None
    named = re.search(r"-(\d+)$", pull.branch) or re.match(r"(?:.*/)?(\d+)-", pull.branch)
    if named and int(named.group(1)) in open_issues:
        return int(named.group(1))
    return None


def _judge(pull: PullRequest, project: Project, now: datetime) -> tuple[State, Reason | None]:
    """Where a pull request stands, from the checks of its last commit."""
    if pull.draft:
        # Its author says it is not ready: nothing to approve, nothing to merge, nothing stuck.
        return "checking", None
    gate = project.gate
    others = [check.state for check in pull.checks if check.name != gate]
    gate_state = next((check.state for check in pull.checks if check.name == gate), None)
    old = now - pull.updated_at > STUCK_AFTER
    if "failure" in others:
        # The agent that opened it is expected to fix it; only a failure that stays is the owner's.
        return ("needs_you", "stuck") if old else ("checking", None)
    if "pending" in others:
        # The look is not asked for while the review is pending: the change may still be
        # rewritten. A review that is the only thing pending for this long was never asked for,
        # or the reviewer does not answer: nobody else will notice.
        running = [
            check.name
            for check in pull.checks
            if check.state == "pending" and check.name not in (gate, project.review)
        ]
        return ("needs_you", "stuck") if old and not running else ("checking", None)
    if others and gate_state == "pending":
        return "needs_you", "design"
    return ("needs_you", "stuck") if old else ("checking", None)


def _review(pull: PullRequest | None, project: Project) -> Review | None:
    """What the project's review check says of the pull request's last commit."""
    checks = pull.checks if pull else []
    state = next((check.state for check in checks if check.name == project.review), None)
    if state == "pending":
        return "waiting"
    return "problems" if state == "failure" else None


_HEADING = re.compile(r"\s{0,3}#{1,6}\s+(?P<name>.*?)\s*#*\s*")
_PART = re.compile(r"\s*[-*+]\s+\[[ xX]\]\s+#(?P<number>\d{1,9})\b.*")


def _parts(body: str) -> list[int]:
    """The issues a request lists under "Parts", in its order: the task list `take-a-request` writes.

    Only the numbers are taken. A box's tick is not read: whether a part is done is asked of the
    part itself.
    """
    found: list[int] = []
    inside = False
    for line in body.splitlines():
        heading = _HEADING.fullmatch(line)
        if heading:
            inside = heading["name"].casefold() == "parts"
            continue
        part = _PART.fullmatch(line) if inside else None
        if part and int(part["number"]) not in found:
            found.append(int(part["number"]))
    return found


#: The levels, from the one that needs least model to the one that needs most.
_LEVELS: tuple[Level, ...] = ("light", "standard", "demanding")


def _level(labels: list[str]) -> Level | None:
    """The level an issue's labels give it; between two, the higher one (AGENTS.md, "Issues")."""
    named = {
        label.casefold().removeprefix("level:")
        for label in labels
        if label.casefold().startswith("level:")
    }
    return next((level for level in reversed(_LEVELS) if level in named), None)


def _owner_first(labels: list[str], project: Project) -> bool:
    held = {project.labels.request.casefold(), project.labels.plan.casefold()}
    return any(label.casefold() in held for label in labels)


def _task(
    project: Project,
    state: State,
    reason: Reason | None,
    issue: Issue | None,
    pull: PullRequest | None,
) -> Task:
    lead = issue or pull
    if lead is None:
        raise ValueError("A task is an issue, a pull request, or both.")
    engine: Engine | None = None
    if pull is not None and pull.branch.startswith(("claude/", "codex/")):
        engine = "claude" if pull.branch.startswith("claude/") else "codex"
    return Task(
        id=f"{project.repo}#{issue.number}" if issue else f"{project.repo}!{lead.number}",
        project=project.name,
        repo=project.repo,
        title=lead.title,
        state=state,
        reason=reason,
        engine=engine,
        level=_level(issue.labels) if issue else None,
        owner_first=issue is not None and _owner_first(issue.labels, project),
        issue=Link(number=issue.number, url=issue.url) if issue else None,
        pull=Link(number=pull.number, url=pull.url) if pull else None,
        head=pull.head if pull else None,
        automatic=pull is not None and issue is None and _is_bot(pull.author),
        checks=pull.checks if pull else [],
        review=_review(pull, project),
        findings=pull.findings if pull else [],
        updated_at=max(issue.updated_at, pull.updated_at) if issue and pull else lead.updated_at,
    )
