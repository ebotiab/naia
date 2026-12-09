"""GET /api/overview: every project's tasks in one answer, whatever GitHub does."""

import datetime as dt
from pathlib import Path

import httpx

from naia.api.main import create_app
from naia.api.routes import get_overview_service
from naia.github import GitHubProblem, Issue, Snapshot
from naia.overview import OverviewService
from naia.settings import Settings

NOW = dt.datetime(2026, 12, 9, 15, 0, tzinfo=dt.UTC)
TWO = '[[project]]\nrepo = "o/works"\n\n[[project]]\nrepo = "o/broken"\nname = "Broken"\n'


class GitHub:
    """Stands in for GitHub: one approved issue in every repository but o/broken."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    async def fetch(self, repo: str) -> Snapshot:
        self.asked.append(repo)
        if repo == "o/broken":
            raise GitHubProblem(
                "The GitHub CLI is not signed in. Run `gh auth login` in a terminal."
            )
        issue = Issue(
            number=3,
            title="Add a thing",
            url=f"https://github.com/{repo}/issues/3",
            labels=["approved"],
            open=True,
            claimed=False,
            updated_at=NOW - dt.timedelta(minutes=5),
            closed_at=None,
        )
        return Snapshot(repo=repo, issues=[issue], pulls=[], truncated=True)


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> dt.datetime:
        return self.now


def projects_file(tmp_path: Path, content: str | None) -> Path:
    path = tmp_path / "projects.toml"
    if content is not None:
        path.write_text(content, encoding="utf-8")
    return path


def http(service: OverviewService) -> httpx.AsyncClient:
    app = create_app()
    app.dependency_overrides[get_overview_service] = lambda: service
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


async def test_a_project_that_cannot_be_read_does_not_hide_the_others(tmp_path: Path) -> None:
    service = OverviewService(projects_file(tmp_path, TWO), GitHub().fetch, clock=Clock())
    async with http(service) as client:
        response = await client.get("/api/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["problem"] is None
    assert body["read_at"] == "2026-12-09T15:00:00Z"
    works, broken = body["projects"]
    assert (works["name"], works["repo"], works["url"]) == (
        "works",
        "o/works",
        "https://github.com/o/works",
    )
    assert works["problem"] is None
    assert works["truncated"] is True
    assert [(task["id"], task["state"]) for task in works["tasks"]] == [("o/works#3", "ready")]
    assert broken["name"] == "Broken"
    assert (
        broken["problem"] == "The GitHub CLI is not signed in. Run `gh auth login` in a terminal."
    )
    assert broken["tasks"] == []
    assert broken["truncated"] is False


async def test_an_unexpected_error_in_one_project_does_not_blank_the_rest(tmp_path: Path) -> None:
    github = GitHub()

    async def fetch(repo: str) -> Snapshot:
        if repo == "o/broken":
            raise RuntimeError("a bug nobody foresaw")
        return await github.fetch(repo)

    service = OverviewService(projects_file(tmp_path, TWO), fetch, clock=Clock())
    async with http(service) as client:
        response = await client.get("/api/overview")
    assert response.status_code == 200
    works, broken = response.json()["projects"]
    assert [task["id"] for task in works["tasks"]] == ["o/works#3"]
    assert broken["tasks"] == []
    assert "unexpected" in broken["problem"]
    assert "nobody foresaw" not in broken["problem"]


async def test_github_is_asked_again_only_after_thirty_seconds_or_on_refresh(
    tmp_path: Path,
) -> None:
    github, clock = GitHub(), Clock()
    service = OverviewService(
        projects_file(tmp_path, '[[project]]\nrepo = "o/works"\n'), github.fetch, clock=clock
    )
    await service.overview()
    clock.now += dt.timedelta(seconds=29)
    await service.overview()
    assert github.asked == ["o/works"]
    clock.now += dt.timedelta(seconds=2)
    await service.overview()
    assert github.asked == ["o/works", "o/works"]
    async with http(service) as client:
        await client.get("/api/overview")
        assert len(github.asked) == 2
        await client.get("/api/overview", params={"refresh": "true"})
    assert len(github.asked) == 3


async def test_a_failed_read_is_tried_again_on_the_next_request(tmp_path: Path) -> None:
    github = GitHub()
    service = OverviewService(
        projects_file(tmp_path, '[[project]]\nrepo = "o/broken"\n'), github.fetch, clock=Clock()
    )
    await service.overview()
    await service.overview()
    assert github.asked == ["o/broken", "o/broken"]


async def test_states_follow_the_clock_even_from_the_cache(tmp_path: Path) -> None:
    # A snapshot kept for a few seconds is judged with the time of each request, not of the read.
    github, clock = GitHub(), Clock()
    service = OverviewService(
        projects_file(tmp_path, '[[project]]\nrepo = "o/works"\n'),
        github.fetch,
        ttl=dt.timedelta(days=30),
        clock=clock,
    )
    first = await service.overview()
    clock.now += dt.timedelta(days=1)
    second = await service.overview()
    assert (first.read_at, second.read_at) == (NOW, NOW + dt.timedelta(days=1))
    assert github.asked == ["o/works"]


async def test_a_projects_file_that_cannot_be_used_is_said_not_thrown(tmp_path: Path) -> None:
    path = projects_file(tmp_path, '[[project]]\nrepo = "no-slash"\n')
    service = OverviewService(path, GitHub().fetch, clock=Clock())
    async with http(service) as client:
        response = await client.get("/api/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["projects"] == []
    assert str(path) in body["problem"]
    assert body["projects_file"] == str(path)


async def test_no_projects_file_yet_is_no_projects_and_no_problem(tmp_path: Path) -> None:
    service = OverviewService(projects_file(tmp_path, None), GitHub().fetch, clock=Clock())
    overview = await service.overview()
    assert (overview.projects, overview.problem) == ([], None)


def test_the_app_reads_the_owners_file_from_the_settings(tmp_path: Path) -> None:
    # conftest points the setting at a file of this test; the default is the owner's own.
    service = create_app().state.overview
    assert isinstance(service, OverviewService)
    assert service.projects_file == tmp_path / "projects.toml"
    assert Settings.model_fields["projects_file"].default == Path("~/.naia/projects.toml")
