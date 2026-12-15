"""Everything the visor shows, in one answer: each project's tasks, read from GitHub.

A repository's snapshot is kept for a few seconds, so a visor that refreshes itself (or two tabs)
does not ask GitHub every time. Tasks are derived on every request with the time of that request:
a wait that just crossed a threshold shows at once, even from a kept snapshot.
"""

import asyncio
import sqlite3
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

import logfire
from pydantic import BaseModel

from .actions import ActionLog, Launched, Told
from .board import Task, derive_tasks, in_order
from .codex import offers_codex
from .github import (
    CODEX_APP,
    GitHubProblem,
    Runner,
    Snapshot,
    claudes_findings,
    fetch_snapshot,
    opened_through,
)
from .launch import CLAUDE, LAUNCH_WINDOW
from .projects import Project, ProjectsProblem, load_projects
from .questions import latest_question
from .reply import is_his_answer
from .tell import TOLD_WINDOW


class ProjectView(BaseModel):
    name: str
    repo: str
    #: The repository's page on GitHub.
    url: str
    #: Why GitHub could not be read for this project, as one plain sentence; else None.
    problem: str | None
    #: The repository has more open issues or pull requests than NaIA reads: tasks are the latest.
    truncated: bool
    #: The project has a routine: the owner can ask for a change in his own words (ask.py).
    can_ask: bool = False
    tasks: list[Task]


class Overview(BaseModel):
    projects: list[ProjectView]
    #: Why the list of projects could not be used, as one plain sentence; else None.
    problem: str | None
    #: Where the list of projects lives, so the visor can say what to edit.
    projects_file: str
    read_at: datetime


def _utc_now() -> datetime:
    return datetime.now(UTC)


class OverviewService:
    def __init__(
        self,
        projects_file: Path,
        fetch: Callable[[str], Awaitable[Snapshot]] = fetch_snapshot,
        ttl: timedelta = timedelta(seconds=30),
        clock: Callable[[], datetime] = _utc_now,
        log: ActionLog | None = None,
        run: Runner | None = None,
    ) -> None:
        self.projects_file = projects_file.expanduser()
        self._fetch = fetch
        self._ttl = ttl
        self._clock = clock
        self._log = log
        #: How one comment is read from GitHub, to see whose an answer is; None: answers on the
        #: issue are believed (tests of everything else).
        self._run = run
        #: Per repository and comment: whether that answer is the owner's own. Who wrote a
        #: comment never changes, so it is asked once.
        self._his: dict[tuple[str, int], bool] = {}
        #: Per repository and pull request: the app it was opened through, which says who wrote
        #: it and never changes.
        self._opened: dict[tuple[str, int], str | None] = {}
        #: Per repository, pull request and commit: when Claude's verdicts on it were read, and
        #: what they found. Kept as long as a snapshot.
        self._found: dict[tuple[str, int, str], tuple[datetime, list[str]]] = {}
        #: Per repository: when it was read, and what GitHub answered. Failed reads are not kept.
        self._kept: dict[str, tuple[datetime, Snapshot]] = {}

    def project(self, repo: str) -> Project | None:
        """The project of that repository in the owner's list; None when it is not there."""
        try:
            return next((p for p in load_projects(self.projects_file) if p.repo == repo), None)
        except ProjectsProblem:
            return None

    async def fresh(self, repo: str) -> Snapshot:
        """The repository as GitHub has it right now, kept for the next overview."""
        snapshot = await self._fetch(repo)
        self._kept[repo] = (self._clock(), snapshot)
        return snapshot

    def forget(self, repo: str) -> None:
        """Something just changed in the repository: the next overview asks GitHub again."""
        self._kept.pop(repo, None)

    @property
    def clock(self) -> Callable[[], datetime]:
        return self._clock

    async def overview(self, *, refresh: bool = False) -> Overview:
        """Every project with its tasks. `refresh` asks GitHub again whatever is kept."""
        now = self._clock()
        try:
            projects = load_projects(self.projects_file)
            problem = None
        except ProjectsProblem as error:
            projects, problem = [], str(error)
        views = await asyncio.gather(*(self._view(project, now, refresh) for project in projects))
        return Overview(
            projects=views, problem=problem, projects_file=str(self.projects_file), read_at=now
        )

    async def _view(self, project: Project, now: datetime, refresh: bool) -> ProjectView:
        url = f"https://github.com/{project.repo}"
        kept = self._kept.get(project.repo)
        if kept is not None and not refresh and now - kept[0] < self._ttl:
            snapshot = kept[1]
        else:
            try:
                snapshot = await self._fetch(project.repo)
            except GitHubProblem as error:
                return ProjectView(
                    name=project.name,
                    repo=project.repo,
                    url=url,
                    problem=str(error),
                    truncated=False,
                    can_ask=project.claude is not None,
                    tasks=[],
                )
            except Exception:
                # A bug in reading one project must not blank the others. The trace has the detail;
                # the owner gets a sentence, not an exception's text.
                logfire.exception("reading {repo} failed unexpectedly", repo=project.repo)
                return ProjectView(
                    name=project.name,
                    repo=project.repo,
                    url=url,
                    problem="NaIA hit an unexpected error reading this project. Its log has the detail.",
                    truncated=False,
                    can_ask=project.claude is not None,
                    tasks=[],
                )
            self._kept[project.repo] = (now, snapshot)
        return ProjectView(
            name=project.name,
            repo=project.repo,
            url=url,
            problem=None,
            truncated=snapshot.truncated,
            can_ask=project.claude is not None,
            tasks=in_order(
                [
                    self._with_record(
                        project,
                        await self._read_by_another(
                            project, await self._checked(project, snapshot, task), now
                        ),
                        now,
                    )
                    for task in derive_tasks(project, snapshot, now)
                ]
            ),
        )

    async def _checked(self, project: Project, snapshot: Snapshot, task: Task) -> Task:
        """The task, with "he answered" taken back when the answer on the issue is not his.

        A session comments with the owner's login, and could write an answer mark itself. The
        board cannot tell (github.py); one read of that comment can, and is kept.
        """
        if task.reason != "unheard" or task.issue is None or self._run is None:
            return task
        number = task.issue.number
        issue = next((i for i in snapshot.issues if i.open and i.number == number), None)
        asked = latest_question(issue, project.labels.blocked) if issue else None
        if asked is None or asked.answer is None or self._wrote(project.repo, number, asked.answer):
            return task
        key = (project.repo, asked.answer)
        if key not in self._his:
            his = await is_his_answer(self._run, project.repo, asked.answer, asked.question.id)
            if his is None:
                # GitHub will not say right now: believe the issue, and ask again next time.
                return task
            self._his[key] = his
        if self._his[key]:
            return task
        waiting = asked.question.model_copy(update={"answered_at": None})
        return task.model_copy(update={"reason": "blocked", "question": waiting})

    async def _read_by_another(self, project: Project, task: Task, now: datetime) -> Task:
        """The task, with what Claude found in place of what Codex wrote of a change of its own.

        The reviewer is never the writer (docs/review-gate/): a pull request a Codex task opened
        is read by Claude, whose findings are in its verdict on the pull request, not in the
        threads the board read. Asked only of a change whose review failed.
        """
        if task.review != "problems" or task.pull is None or task.head is None or not self._run:
            return task
        number = task.pull.number
        try:
            if (project.repo, number) not in self._opened:
                self._opened[project.repo, number] = await opened_through(
                    project.repo, number, self._run
                )
        except GitHubProblem:
            # GitHub will not say who wrote it right now. What the board read may be the
            # writer's own words about its change: show nothing, and ask again next time.
            return task.model_copy(update={"findings": []})
        if self._opened[project.repo, number] != CODEX_APP:
            return task
        key = (project.repo, number, task.head)
        kept = self._found.get(key)
        if kept is None or now - kept[0] >= self._ttl:
            try:
                kept = (now, await claudes_findings(project.repo, number, task.head, self._run))
            except GitHubProblem:
                # Nothing is better than the writer's own words: the card sends him to GitHub.
                return task.model_copy(update={"findings": []})
            self._found[key] = kept
        return task.model_copy(update={"findings": kept[1]})

    def _wrote(self, repo: str, issue: int, comment: int) -> bool:
        """Whether that comment is an answer NaIA itself wrote for the owner, by its record."""
        if self._log is None:
            return False
        try:
            reply = self._log.latest("reply", repo, issue)
        except sqlite3.Error:
            return False
        return (
            reply is not None
            and reply.outcome == "done"
            and reply.detail.get("comment") == str(comment)
        )

    def _with_record(self, project: Project, task: Task, now: datetime) -> Task:
        """The task with what only NaIA's record knows: an approval that did not merge, whether
        the task can be launched and whether it just was, and what came of answering its
        session's question."""
        if self._log is None:
            return task
        try:
            return self._from_record(self._log, project, task, now)
        except sqlite3.Error:
            # The record is extra knowledge: without it the board still shows what GitHub says.
            logfire.exception("the record of actions could not be read")
            return task

    @staticmethod
    def _from_record(log: ActionLog, project: Project, task: Task, now: datetime) -> Task:
        if task.pull is not None and task.state != "done":
            approval = log.latest("approve", project.repo, task.pull.number)
            if approval is not None and (approval.outcome, approval.code) == ("failed", task.head):
                return task.model_copy(update={"state": "needs_you", "reason": "unmerged"})
        if task.question is not None and task.issue is not None:
            return OverviewService._answered(log, project, task, now)
        codex = offers_codex(project, task.level, owner_first=task.owner_first)
        if (project.claude is None and not codex) or task.state != "ready" or task.issue is None:
            return task
        latest = log.latest("launch", project.repo, task.issue.number)
        if latest is None or latest.outcome == "failed" or now - latest.started_at >= LAUNCH_WINDOW:
            return task.model_copy(
                update={"can_launch": project.claude is not None, "can_launch_codex": codex}
            )
        # A line still `started` after its request ended means NaIA was cut short: it cannot tell.
        outcome = "unknown" if latest.outcome == "started" else latest.outcome
        launched = Launched(
            at=latest.started_at,
            session_url=latest.detail.get("session_url"),
            outcome=outcome,
            engine="codex" if latest.detail.get("engine") == "codex" else "claude",
        )
        return task.model_copy(update={"launched": launched})

    @staticmethod
    def _answered(log: ActionLog, project: Project, task: Task, now: datetime) -> Task:
        """A parked task with a question: whether he answered it, and whether its session knows."""
        question, issue = task.question, task.issue
        if question is None or issue is None:
            return task
        update: dict[str, object] = {}
        launch = log.latest("launch", project.repo, issue.number)
        if launch is not None and launch.outcome == "done":
            page = launch.detail.get("session_url")
            if page is not None and page.startswith(CLAUDE):
                update["session_url"] = page
        if question.answered_at is None:
            # GitHub can be a moment behind a comment NaIA just wrote: the record knows.
            reply = log.latest("reply", project.repo, issue.number)
            if reply is None or (reply.code, reply.outcome) != (str(question.id), "done"):
                return task.model_copy(update=update)
            question = question.model_copy(
                update={"answered_at": reply.finished_at or reply.started_at}
            )
            update |= {"question": question, "reason": "unheard"}
        tell = log.latest("tell", project.repo, issue.number)
        if tell is not None and tell.code == str(question.id):
            # A line still `started` after its request ended means NaIA was cut short.
            told = Told.model_validate(
                {"at": tell.started_at, "outcome": tell.detail.get("told", "unknown")}
            )
            update["told"] = told
            if told.outcome == "delivered" and now - told.at < TOLD_WINDOW:
                # The session knows: the task is moving again until it says otherwise.
                update |= {"state": "in_progress", "reason": None}
        return task.model_copy(update=update)
