"""The installed copy serves the built visor itself, so NaIA lives at one address."""

from pathlib import Path

import httpx
import pytest

from naia.api.main import create_app
from naia.settings import PREFIX, get_settings

PAGE = "<!doctype html><title>NaIA</title>"
SCRIPT = "console.log('the visor')"


@pytest.fixture
def installed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A copy of NaIA with its visor built, as `make install` leaves it."""
    folder = tmp_path / "app"
    built = folder / "frontend" / "dist"
    (built / "assets").mkdir(parents=True)
    (built / "index.html").write_text(PAGE)
    (built / "assets" / "app.js").write_text(SCRIPT)
    (folder / "secret.txt").write_text("not the visor's")
    monkeypatch.setenv(f"{PREFIX}INSTALL_FOLDER", str(folder))
    get_settings.cache_clear()
    return folder


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app()), base_url="http://127.0.0.1"
    )


@pytest.mark.usefixtures("installed")
async def test_the_address_opens_the_visor() -> None:
    async with client() as http:
        response = await http.get("/")
    assert response.status_code == 200
    assert response.text == PAGE
    # The page names the files of this version: after an update the browser must ask again.
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.usefixtures("installed")
async def test_the_visors_files_are_served() -> None:
    async with client() as http:
        response = await http.get("/assets/app.js")
    assert response.status_code == 200
    assert response.text == SCRIPT


@pytest.mark.usefixtures("installed")
async def test_a_screens_own_address_opens_the_visor_too() -> None:
    # /board is a screen of the visor, not a file: reloading there must not be a 404.
    async with client() as http:
        response = await http.get("/board")
    assert response.status_code == 200
    assert response.text == PAGE


@pytest.mark.usefixtures("installed")
async def test_the_api_still_answers_under_its_own_address() -> None:
    async with client() as http:
        health = await http.get("/api/healthz")
        nowhere = await http.get("/api/nowhere")
    assert health.json()["status"] == "ok"
    # A route the API does not have is a 404, never the visor's page with a 200.
    assert nowhere.status_code == 404
    assert PAGE not in nowhere.text


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize(
    "path", ["/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt"]
)
async def test_nothing_outside_the_built_visor_is_served(path: str) -> None:
    async with client() as http:
        response = await http.get(path)
    assert "not the visor's" not in response.text


async def test_a_link_out_of_the_built_visor_is_not_followed(installed: Path) -> None:
    (installed / "frontend" / "dist" / "leak.txt").symlink_to(installed / "secret.txt")
    async with client() as http:
        response = await http.get("/leak.txt")
    assert response.status_code == 404


@pytest.mark.usefixtures("installed")
@pytest.mark.parametrize("path", ["/API/session", "/Api/nowhere", "/assets/gone.js", "/logo.png"])
async def test_what_is_not_a_screen_is_not_answered_with_the_page(path: str) -> None:
    # A file that is not there, or the API under another spelling: a 404, never the page.
    async with client() as http:
        response = await http.get(path)
    assert response.status_code == 404
    assert PAGE not in response.text


@pytest.mark.parametrize("path", ["/docs", "/redoc"])
async def test_the_api_has_no_page_of_its_own_that_loads_scripts_from_elsewhere(path: str) -> None:
    # FastAPI's documentation pages load scripts from a CDN, on an address where a script can
    # read the owner's token. NaIA's contract is backend/openapi.json.
    async with client() as http:
        response = await http.get(path)
    assert response.status_code == 404


async def test_a_working_copy_serves_only_the_api() -> None:
    # `make dev`: Vite serves the visor, the API has no page of its own.
    async with client() as http:
        response = await http.get("/")
    assert response.status_code == 404


async def test_a_copy_whose_visor_was_not_built_still_starts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(f"{PREFIX}INSTALL_FOLDER", str(tmp_path / "app"))
    get_settings.cache_clear()
    async with client() as http:
        health = await http.get("/api/healthz")
        page = await http.get("/")
    assert health.status_code == 200
    assert page.status_code == 404
