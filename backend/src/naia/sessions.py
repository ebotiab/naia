"""The sessions NaIA launched, Claude's and Codex's, and whether each is still at work.

NaIA's record (actions.py) knows what it launched, on which issue, when, and the session's page.
Whether a session still works is not asked of Claude: it is read off the task on the board, which
GitHub decides (board.py). A session works while its task is waiting to be taken (for a while),
claimed or being checked; it finished when the task is done, waits for the owner's approval of
how it looks, or left the board; it needs the owner when its task is stuck, blocked or went quiet.
A session that split a request into parts goes on with the first one, so its status is that part's:
each other part has its own session. A launch Claude refused started nothing, and is not a session.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from .actions import Action, ActionLog
from .board import Link, Task
from .launch import LAUNCH_WINDOW
from .overview import Overview

Status = Literal["working", "finished", "needs_you", "unknown"]

#: How many launches the screen lists, newest first.
MOST = 50


class SessionView(BaseModel):
    #: The project's name, as the visor shows it; the repository when it left the owner's list.
    project: str
    repo: str
    issue: Link
    #: The task's title, when the board has the task; None when it left the board.
    title: str | None
    launched_at: datetime
    #: The session's page on claude.ai, when the launch answered with one. A Codex task has none.
    session_url: str | None
    #: Who works on it: a Claude session or a Codex cloud task.
    engine: Literal["claude", "codex"] = "claude"
    status: Status


def list_sessions(log: ActionLog, overview: Overview, now: datetime) -> list[SessionView]:
    """NaIA's latest launches, newest first, each with the state of its task."""
    sessions: list[SessionView] = []
    for launch in log.recent("launch", MOST * 2):
        if launch.outcome == "failed":
            continue
        sessions.append(_view(launch, overview, now))
        if len(sessions) == MOST:
            break
    return sessions


def _view(launch: Action, overview: Overview, now: datetime) -> SessionView:
    project = next((p for p in overview.projects if p.repo == launch.repo), None)
    task = None
    if project is not None:
        task = next(
            (t for t in project.tasks if t.issue is not None and t.issue.number == launch.number),
            None,
        )
    if launch.outcome != "done":
        # `unknown`, or `started` after its request ended: NaIA cannot tell whether it started.
        status: Status = "unknown"
    elif project is None or project.problem is not None:
        status = "unknown"
    else:
        followed = task
        if task is not None and task.parts is not None:
            # A request the session split into its parts: it goes on with the first one.
            first = task.parts.first
            followed = next(
                (t for t in project.tasks if t.issue is not None and t.issue.number == first),
                None,
            )
        if followed is None and task is not None and project.truncated:
            # GitHub gave NaIA only part of the open issues: the first part may still be open.
            status = "unknown"
        else:
            status = _status(followed, launch, now)
    return SessionView(
        project=project.name if project is not None else launch.repo,
        repo=launch.repo,
        issue=task.issue
        if task is not None and task.issue is not None
        else Link(
            number=launch.number,
            url=f"https://github.com/{launch.repo}/issues/{launch.number}",
        ),
        title=task.title if task is not None else None,
        launched_at=launch.started_at,
        session_url=launch.detail.get("session_url"),
        engine="codex" if launch.detail.get("engine") == "codex" else "claude",
        status=status,
    )


def _status(task: Task | None, launch: Action, now: datetime) -> Status:
    if task is None or task.state in ("done", "idea"):
        # Closed more than a week ago, or handed back as an idea.
        return "finished"
    if task.state == "ready":
        # Not taken yet: a session takes a few minutes. After the window, it never took it.
        return "working" if now - launch.started_at < LAUNCH_WINDOW else "needs_you"
    if task.state == "needs_you":
        return "finished" if task.reason == "design" else "needs_you"
    return "working"
