"""The two routes that give the visor a change's screenshots."""

import datetime as dt
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI

from naia.api.main import create_app
from naia.api.routes import get_shot_store
from naia.github import GitHubProblem
from naia.settings import Settings
from naia.shots import ShotSet, ShotsProblem, ShotStore

from .test_shots import HEAD, PNG, REPO, GitHub

NOW = dt.datetime(2026, 12, 9, 18, 0, tzinfo=dt.UTC)
ASKED: dict[str, str | int] = {"repo": REPO, "head": HEAD}


def app_with(tmp_path: Path, github: GitHub | None = None) -> FastAPI:
    (tmp_path / "projects.toml").write_text(f'[[project]]\nrepo = "{REPO}"\n', encoding="utf-8")
    app = create_app()
    if github is not None:
        store = ShotStore(
            tmp_path / "shots", run=github.run, download=github.download, clock=lambda: NOW
        )
        app.dependency_overrides[get_shot_store] = lambda: store
    return app


def http(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


async def test_the_screens_that_changed_come_back(tmp_path: Path) -> None:
    async with http(app_with(tmp_path, GitHub(tmp_path))) as client:
        response = await client.get("/api/shots", params=ASKED)
    assert response.status_code == 200
    assert response.json() == {
        "state": "ready",
        "screens": [
            {"id": 0, "name": "home", "view": "desktop", "status": "changed"},
            {"id": 1, "name": "settings", "view": "desktop", "status": "added"},
            {"id": 2, "name": "old", "view": "desktop", "status": "removed"},
        ],
        "same": 2,
    }


async def test_a_picture_comes_back_as_a_png_for_this_page_only(tmp_path: Path) -> None:
    async with http(app_with(tmp_path, GitHub(tmp_path))) as client:
        await client.get("/api/shots", params=ASKED)
        response = await client.get(
            "/api/shots/image", params=ASKED | {"screen": 0, "side": "after"}
        )
    assert response.status_code == 200
    assert response.content == PNG + b"2"
    assert response.headers["content-type"] == "image/png"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cross-origin-resource-policy"] == "same-origin"
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "asked",
    [
        pytest.param({"screen": 1, "side": "before"}, id="an added screen has no before"),
        pytest.param({"screen": 99, "side": "after"}, id="no such screen"),
        pytest.param({"screen": 0, "side": "after", "head": "f" * 40}, id="a set NaIA never read"),
    ],
)
async def test_a_picture_naia_does_not_hold_is_not_found(
    tmp_path: Path, asked: dict[str, str | int]
) -> None:
    async with http(app_with(tmp_path, GitHub(tmp_path))) as client:
        await client.get("/api/shots", params=ASKED)
        response = await client.get("/api/shots/image", params=ASKED | asked)
    assert response.status_code == 404
    assert "detail" in response.json()


@pytest.mark.parametrize("path", ["/api/shots", "/api/shots/image"])
async def test_a_repository_that_is_not_the_owners_is_not_found(tmp_path: Path, path: str) -> None:
    github = GitHub(tmp_path)
    async with http(app_with(tmp_path, github)) as client:
        response = await client.get(
            path, params={"repo": "someone/else", "head": HEAD, "screen": 0, "side": "after"}
        )
    assert response.status_code == 404
    assert github.asked == []


@pytest.mark.parametrize(
    ("path", "asked"),
    [
        ("/api/shots", {"head": "main"}),
        ("/api/shots", {"head": "A" * 40}),
        ("/api/shots", {"repo": "../.."}),
        ("/api/shots/image", {"screen": 0, "side": "sideways"}),
        ("/api/shots/image", {"screen": -1, "side": "after"}),
        ("/api/shots/image", {"screen": 0, "side": "after", "head": "../" * 13 + "a"}),
    ],
)
async def test_what_is_not_a_repository_a_commit_a_screen_and_a_side_is_refused(
    tmp_path: Path, path: str, asked: dict[str, str | int]
) -> None:
    github = GitHub(tmp_path)
    async with http(app_with(tmp_path, github)) as client:
        response = await client.get(path, params=ASKED | asked)
    assert response.status_code == 422
    assert github.asked == []


class Failing:
    """A store that cannot find anything, for the reason it is given."""

    def __init__(self, problem: Exception) -> None:
        self.problem = problem

    async def find(self, repo: str, head: str) -> ShotSet:
        raise self.problem


@pytest.mark.parametrize(
    ("problem", "sentence"),
    [
        (
            ShotsProblem("one of its files is not a PNG picture"),
            "The screenshots of this change cannot be used: one of its files is not a PNG picture.",
        ),
        (GitHubProblem("The GitHub CLI is not signed in."), "The GitHub CLI is not signed in."),
    ],
)
async def test_a_problem_is_one_plain_sentence(
    tmp_path: Path, problem: Exception, sentence: str
) -> None:
    app = app_with(tmp_path)
    app.dependency_overrides[get_shot_store] = lambda: Failing(problem)
    async with http(app) as client:
        response = await client.get("/api/shots", params=ASKED)
    assert response.status_code == 502
    assert response.json() == {"detail": sentence}


@pytest.mark.parametrize("path", ["/api/shots", "/api/shots/image"])
async def test_another_page_on_this_mac_gets_nothing(tmp_path: Path, path: str) -> None:
    github = GitHub(tmp_path)
    async with http(app_with(tmp_path, github)) as client:
        await client.get("/api/shots", params=ASKED)
        asked_before = len(github.asked)
        response = await client.get(
            path,
            params=ASKED | {"screen": 0, "side": "after"},
            headers={"Sec-Fetch-Site": "same-site"},
        )
    assert response.status_code == 403
    assert len(github.asked) == asked_before


def test_the_app_keeps_the_screenshots_in_the_folder_of_the_settings(tmp_path: Path) -> None:
    store = create_app().state.shots
    assert isinstance(store, ShotStore)
    assert store.folder == tmp_path / "shots"
    assert Settings.model_fields["shots_folder"].default == Path("~/.naia/shots")
