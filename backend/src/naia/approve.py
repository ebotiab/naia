"""Approving a visible change for the owner: the gate's status on one commit, then the merge.

The approval is a commit status with the gate's name on the exact commit the owner looked at.
Branch protection requires that status, so nothing merges without it, and a later push gets a
new commit that the approval does not cover. NaIA looks at GitHub again before acting: what it
approves is green, waiting at the gate, and still the commit the visor showed.
"""

from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from .actions import ActionLog
from .board import derive_tasks
from .github import GitHubProblem, Runner, Snapshot
from .projects import Project


class ActionProblem(Exception):
    """NaIA did not do what was asked. `message` is one plain sentence; `status` the HTTP answer."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


class Approved(BaseModel):
    #: `now`: GitHub merged it. `when_checks_pass`: GitHub will, as soon as the rest is green.
    merged: Literal["now", "when_checks_pass"]


async def approve_design(
    project: Project,
    pull: int,
    head: str,
    *,
    fetch: Callable[[str], Awaitable[Snapshot]],
    run: Runner,
    log: ActionLog,
    clock: Callable[[], datetime],
) -> Approved:
    """Approve pull request `pull` of the project at commit `head`, and merge it."""
    try:
        snapshot = await fetch(project.repo)
    except GitHubProblem as error:
        raise ActionProblem(502, str(error)) from error
    task = next(
        (
            task
            for task in derive_tasks(project, snapshot, clock())
            if task.pull and task.pull.number == pull
        ),
        None,
    )
    waiting = task is not None and (task.state, task.reason) == ("needs_you", "design")
    # Approved before on this very commit, and GitHub did not merge it: only the merge is missing.
    earlier = log.latest("approve", project.repo, pull)
    unmerged = (
        task is not None
        and earlier is not None
        and (earlier.outcome, earlier.code) == ("failed", task.head)
        and bool(task.checks)
        and all(check.state == "success" for check in task.checks)
    )
    if task is None or not (waiting or unmerged):
        raise ActionProblem(409, "This change is no longer waiting for your approval.")
    if task.head != head:
        raise ActionProblem(
            409, "This change was updated after you looked at it. Look again before approving."
        )

    action = log.start("approve", project.repo, pull, head, clock())
    merge = ["pr", "merge", str(pull), "--repo", project.repo, "--squash"]
    # The merge names the commit too: if a push lands in between, GitHub refuses instead of
    # merging something the owner did not see.
    pinned = ["--match-head-commit", head]
    try:
        if waiting:
            await _post_status(run, project, head)
        try:
            await run([*merge, "--auto", *pinned])
            merged: Literal["now", "when_checks_pass"] = "when_checks_pass"
        except GitHubProblem:
            # GitHub refuses "merge when ready" once everything is already green: merge now.
            await run([*merge, *pinned])
            merged = "now"
    except GitHubProblem as error:
        # The commit may now be approved and not merged. The record says so, and the overview
        # keeps the change in front of the owner (reason `unmerged`) until a merge goes through.
        log.finish(action, "failed", {"problem": str(error)}, clock())
        raise ActionProblem(502, str(error)) from error
    log.finish(action, "done", {"merged": merged}, clock())
    return Approved(merged=merged)


async def _post_status(run: Runner, project: Project, head: str) -> None:
    """Mark the commit approved at the project's gate."""
    await run(
        [
            "api",
            f"repos/{project.repo}/statuses/{head}",
            "-f",
            "state=success",
            "-f",
            f"context={project.gate}",
            "-f",
            "description=Approved by the owner in NaIA",
        ]
    )
