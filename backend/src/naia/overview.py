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

from .actions import ActionLog, Launched
from .board import Task, derive_tasks, in_order
from .github import GitHubProblem, Snapshot, fetch_snapshot
from .launch import LAUNCH_WINDOW
from .projects import Project, ProjectsProblem, load_projects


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
    ) -> None:
        self.projects_file = projects_file.expanduser()
        self._fetch = fetch
        self._ttl = ttl
        self._clock = clock
        self._log = log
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
                    self._with_record(project, task, now)
                    for task in derive_tasks(project, snapshot, now)
                ]
            ),
        )

    def _with_record(self, project: Project, task: Task, now: datetime) -> Task:
        """The task with what only NaIA's record knows: an approval that did not merge, whether
        the task can be launched, and whether it just was."""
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
        if project.claude is None or task.state != "ready" or task.issue is None:
            return task
        latest = log.latest("launch", project.repo, task.issue.number)
        if latest is None or latest.outcome == "failed" or now - latest.started_at >= LAUNCH_WINDOW:
            return task.model_copy(update={"can_launch": True})
        # A line still `started` after its request ended means NaIA was cut short: it cannot tell.
        outcome = "unknown" if latest.outcome == "started" else latest.outcome
        launched = Launched(
            at=latest.started_at, session_url=latest.detail.get("session_url"), outcome=outcome
        )
        return task.model_copy(update={"launched": launched})
