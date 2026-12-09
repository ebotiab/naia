"""Approving a visible change: the gate's status on the commit the owner saw, then the merge."""

import datetime as dt
from pathlib import Path

import httpx
import pytest

from naia.actions import ActionLog
from naia.api.main import create_app
from naia.api.routes import get_overview_service, get_runner
from naia.approve import ActionProblem, approve_design
from naia.github import Check, GitHubProblem, Issue, PullRequest, Snapshot
from naia.overview import OverviewService
from naia.projects import Project

NOW = dt.datetime(2026, 12, 9, 15, 0, tzinfo=dt.UTC)
HEAD = "a" * 40
PROJECT = Project(repo="o/r")


def snapshot(
    *, head: str = HEAD, design: str = "pending", backend: str = "success", draft: bool = False
) -> Snapshot:
    issue = Issue(
        number=7,
        title="Make the heading green",
        url="https://github.com/o/r/issues/7",
        labels=["approved"],
        open=True,
        claimed=True,
        updated_at=NOW,
        closed_at=None,
    )
    pull = PullRequest(
        number=14,
        title="Green heading",
        url="https://github.com/o/r/pull/14",
        branch="claude/green-heading-7",
        head=head,
        author="ebotiab",
        draft=draft,
        created_at=NOW,
        updated_at=NOW,
        closes=[7],
        checks=[
            Check.model_validate({"name": "Backend", "state": backend}),
            Check.model_validate({"name": "Design", "state": design}),
        ],
    )
    return Snapshot(repo="o/r", issues=[issue], pulls=[pull], truncated=False)


class GitHub:
    """Stands in for GitHub: gives one snapshot and records every `gh` call."""

    def __init__(self, given: Snapshot, refuse: tuple[str, ...] = ()) -> None:
        self.given = given
        self.refuse = refuse
        self.calls: list[list[str]] = []

    async def fetch(self, repo: str) -> Snapshot:
        return self.given

    async def run(self, args: list[str]) -> str:
        self.calls.append(args)
        if any(word in args for word in self.refuse):
            raise GitHubProblem("GitHub could not be read: the merge was refused")
        return "{}"


def clock() -> dt.datetime:
    return NOW


async def approve(github: GitHub, log: ActionLog, head: str = HEAD, pull: int = 14):
    return await approve_design(
        PROJECT, pull, head, fetch=github.fetch, run=github.run, log=log, clock=clock
    )


@pytest.fixture
def log(tmp_path: Path) -> ActionLog:
    return ActionLog(tmp_path / "naia.db")


async def test_it_marks_the_commit_approved_and_asks_github_to_merge(log: ActionLog) -> None:
    github = GitHub(snapshot())
    result = await approve(github, log)
    assert result.merged == "when_checks_pass"
    status, merge = github.calls
    assert status == [
        "api",
        f"repos/o/r/statuses/{HEAD}",
        "-f",
        "state=success",
        "-f",
        "context=Design",
        "-f",
        "description=Approved by the owner in NaIA",
    ]
    assert merge == [
        "pr",
        "merge",
        "14",
        "--repo",
        "o/r",
        "--squash",
        "--auto",
        "--match-head-commit",
        HEAD,
    ]
    action = log.latest("approve", "o/r", 14)
    assert action is not None
    assert (action.code, action.outcome, action.detail) == (
        HEAD,
        "done",
        {"merged": "when_checks_pass"},
    )


async def test_the_gate_has_the_projects_name(log: ActionLog) -> None:
    github = GitHub(snapshot().model_copy(deep=True))
    github.given.pulls[0].checks[1].name = "Diseño"
    project = Project(repo="o/r", gate="Diseño")
    await approve_design(
        project, 14, HEAD, fetch=github.fetch, run=github.run, log=log, clock=clock
    )
    assert "context=Diseño" in github.calls[0]


async def test_when_github_will_not_wait_it_merges_right_away(log: ActionLog) -> None:
    # Everything is already green: GitHub refuses "merge when ready", so NaIA merges now.
    github = GitHub(snapshot(), refuse=("--auto",))
    result = await approve(github, log)
    assert result.merged == "now"
    assert github.calls[2] == [
        "pr",
        "merge",
        "14",
        "--repo",
        "o/r",
        "--squash",
        "--match-head-commit",
        HEAD,
    ]
    action = log.latest("approve", "o/r", 14)
    assert action is not None
    assert (action.outcome, action.detail) == ("done", {"merged": "now"})


@pytest.mark.parametrize(
    ("given", "head", "pull", "says"),
    [
        (snapshot(head="b" * 40), HEAD, 14, "updated after you looked"),
        (snapshot(backend="failure"), HEAD, 14, "no longer waiting"),
        (snapshot(backend="pending"), HEAD, 14, "no longer waiting"),
        (snapshot(design="success"), HEAD, 14, "no longer waiting"),
        (snapshot(draft=True), HEAD, 14, "no longer waiting"),
        (snapshot(), HEAD, 99, "no longer waiting"),
    ],
)
async def test_what_changed_since_the_owner_looked_is_not_approved(
    log: ActionLog, given: Snapshot, head: str, pull: int, says: str
) -> None:
    github = GitHub(given)
    with pytest.raises(ActionProblem, match=says) as problem:
        await approve(github, log, head=head, pull=pull)
    assert problem.value.status == 409
    assert github.calls == []
    assert log.latest("approve", "o/r", pull) is None


async def test_a_merge_that_fails_after_the_approval_is_recorded_as_failed(log: ActionLog) -> None:
    github = GitHub(snapshot(), refuse=("merge",))
    with pytest.raises(ActionProblem, match="merge was refused") as problem:
        await approve(github, log)
    assert problem.value.status == 502
    assert len(github.calls) == 3
    action = log.latest("approve", "o/r", 14)
    assert action is not None
    assert action.outcome == "failed"
    assert "merge was refused" in action.detail["problem"]


async def test_a_status_that_cannot_be_posted_stops_there(log: ActionLog) -> None:
    github = GitHub(snapshot(), refuse=("api",))
    with pytest.raises(ActionProblem) as problem:
        await approve(github, log)
    assert problem.value.status == 502
    assert len(github.calls) == 1
    action = log.latest("approve", "o/r", 14)
    assert action is not None
    assert action.outcome == "failed"


async def test_an_approved_change_github_did_not_merge_can_be_merged_again(log: ActionLog) -> None:
    github = GitHub(snapshot(), refuse=("merge",))
    with pytest.raises(ActionProblem):
        await approve(github, log)
    # GitHub now shows the gate approved on that commit; only the merge is missing.
    github.given, github.refuse, github.calls = snapshot(design="success"), (), []
    result = await approve(github, log)
    assert result.merged == "when_checks_pass"
    assert [call[:2] for call in github.calls] == [["pr", "merge"]]
    action = log.latest("approve", "o/r", 14)
    assert action is not None
    assert action.outcome == "done"


async def test_merging_again_is_only_for_the_commit_that_was_approved(log: ActionLog) -> None:
    github = GitHub(snapshot(), refuse=("merge",))
    with pytest.raises(ActionProblem):
        await approve(github, log)
    github.given, github.refuse, github.calls = snapshot(head="b" * 40, design="success"), (), []
    with pytest.raises(ActionProblem) as problem:
        await approve(github, log, head="b" * 40)
    assert problem.value.status == 409
    assert github.calls == []


# Through HTTP: the route, its guard and its answers.


def app_with(github: GitHub, tmp_path: Path):
    projects = tmp_path / "projects.toml"
    projects.write_text('[[project]]\nrepo = "o/r"\n', encoding="utf-8")
    app = create_app()
    service = OverviewService(projects, github.fetch, clock=clock, log=app.state.actions)
    app.dependency_overrides[get_overview_service] = lambda: service
    app.dependency_overrides[get_runner] = lambda: github.run
    return app


def http(app) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


async def owner(client: httpx.AsyncClient) -> dict[str, str]:
    return {"X-NaIA-Token": (await client.get("/api/session")).json()["token"]}


BODY = {"repo": "o/r", "pull": 14, "head": HEAD}


async def test_the_route_approves_for_the_owner(tmp_path: Path) -> None:
    github = GitHub(snapshot())
    async with http(app_with(github, tmp_path)) as client:
        response = await client.post("/api/approve", json=BODY, headers=await owner(client))
    assert response.status_code == 200
    assert response.json() == {"merged": "when_checks_pass"}
    assert len(github.calls) == 2


@pytest.mark.parametrize(
    "headers", [{}, {"X-NaIA-Token": "guessed"}, {"Origin": "https://evil.example"}]
)
async def test_the_route_does_nothing_for_anyone_else(
    tmp_path: Path, headers: dict[str, str]
) -> None:
    github = GitHub(snapshot())
    async with http(app_with(github, tmp_path)) as client:
        if "Origin" in headers:
            headers = {**headers, **(await owner(client))}
        response = await client.post("/api/approve", json=BODY, headers=headers)
    assert response.status_code == 403
    assert github.calls == []


async def test_a_form_from_another_page_is_not_a_request(tmp_path: Path) -> None:
    github = GitHub(snapshot())
    async with http(app_with(github, tmp_path)) as client:
        response = await client.post(
            "/api/approve", data={"repo": "o/r", "pull": "14", "head": HEAD}
        )
    assert response.status_code in (403, 422)
    assert github.calls == []


async def test_the_route_says_why_it_did_not_approve(tmp_path: Path) -> None:
    github = GitHub(snapshot(head="b" * 40))
    async with http(app_with(github, tmp_path)) as client:
        response = await client.post("/api/approve", json=BODY, headers=await owner(client))
        unknown = await client.post(
            "/api/approve", json={**BODY, "repo": "o/other"}, headers=await owner(client)
        )
        odd = await client.post(
            "/api/approve", json={**BODY, "head": "not-a-commit"}, headers=await owner(client)
        )
    assert response.status_code == 409
    assert "updated after you looked" in response.json()["detail"]
    assert unknown.status_code == 404
    assert odd.status_code == 422
    assert github.calls == []


async def test_an_approval_that_did_not_merge_stays_in_front_of_the_owner(tmp_path: Path) -> None:
    github = GitHub(snapshot(), refuse=("merge",))
    async with http(app_with(github, tmp_path)) as client:
        failed = await client.post("/api/approve", json=BODY, headers=await owner(client))
        github.given, github.refuse = snapshot(design="success"), ()
        (task,) = (await client.get("/api/overview")).json()["projects"][0]["tasks"]
        again = await client.post("/api/approve", json=BODY, headers=await owner(client))
    assert failed.status_code == 502
    assert (task["state"], task["reason"], task["head"]) == ("needs_you", "unmerged", HEAD)
    assert again.status_code == 200
