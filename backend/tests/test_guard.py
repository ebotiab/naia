"""Only the owner's own visor may change things: a token it fetched, from its own origin."""

import httpx
import pytest
from fastapi import Depends, FastAPI

from naia.api.guard import require_owner
from naia.api.main import create_app

VISOR = "http://localhost:5173"


def guarded() -> FastAPI:
    app = create_app()

    @app.post("/api/change", dependencies=[Depends(require_owner)])
    async def change() -> dict[str, str]:
        return {"changed": "yes"}

    return app


def http(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")


async def token(client: httpx.AsyncClient) -> str:
    response = await client.get("/api/session")
    assert response.status_code == 200
    return response.json()["token"]


async def test_the_visor_gets_a_token_and_can_change_things_with_it() -> None:
    async with http(guarded()) as client:
        headers = {"X-NaIA-Token": await token(client), "Origin": VISOR}
        response = await client.post("/api/change", headers=headers)
    assert response.status_code == 200


async def test_a_request_with_no_origin_and_the_token_is_the_owners_too() -> None:
    # curl, a script of his: no browser, so no Origin.
    async with http(guarded()) as client:
        response = await client.post("/api/change", headers={"X-NaIA-Token": await token(client)})
    assert response.status_code == 200


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Origin": VISOR},
        {"X-NaIA-Token": "guessed", "Origin": VISOR},
        {"X-NaIA-Token": ""},
    ],
)
async def test_without_the_token_nothing_changes(headers: dict[str, str]) -> None:
    async with http(guarded()) as client:
        response = await client.post("/api/change", headers=headers)
    assert response.status_code == 403


async def test_the_token_from_another_site_is_refused() -> None:
    async with http(guarded()) as client:
        headers = {"X-NaIA-Token": await token(client), "Origin": "https://evil.example"}
        response = await client.post("/api/change", headers=headers)
    assert response.status_code == 403


async def test_every_start_has_its_own_token() -> None:
    async with http(create_app()) as one, http(create_app()) as other:
        first, second = await token(one), await token(other)
    assert first != second
    assert len(first) >= 32


@pytest.mark.parametrize(
    "headers",
    [
        {"Origin": "https://evil.example"},
        {"Origin": "http://localhost:3000"},
        {"Sec-Fetch-Site": "cross-site"},
        # Another port of localhost is the same "site" for a browser, and still not the visor.
        {"Sec-Fetch-Site": "same-site"},
    ],
)
async def test_the_token_is_not_given_to_another_page(headers: dict[str, str]) -> None:
    async with http(create_app()) as client:
        response = await client.get("/api/session", headers=headers)
    assert response.status_code == 403
    assert "token" not in response.text


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Sec-Fetch-Site": "same-origin"},
        {"Sec-Fetch-Site": "none"},
        {"Origin": VISOR, "Sec-Fetch-Site": "same-origin"},
    ],
)
async def test_the_token_is_given_to_the_visor(headers: dict[str, str]) -> None:
    async with http(create_app()) as client:
        response = await client.get("/api/session", headers=headers)
    assert response.status_code == 200
