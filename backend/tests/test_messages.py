"""Tests of the example route, /api/messages: they go when the example goes (change-the-api)."""

import httpx
import pytest

from naia.api import routes
from naia.api.main import create_app


async def test_messages() -> None:
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as http:
        response = await http.get("/api/messages")
    assert response.status_code == 200
    assert [m["text"] for m in response.json()] == ["Hello from FastAPI"]


async def test_a_message_is_added_and_read_back(monkeypatch: pytest.MonkeyPatch) -> None:
    # The example keeps its messages in memory: give this test its own copy.
    monkeypatch.setattr(routes, "MESSAGES", routes.MESSAGES[:1])
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as http:
        created = await http.post("/api/messages", json={"text": "A new one"})
        listed = await http.get("/api/messages")
        found = await http.get(f"/api/messages/{created.json()['id']}")
        missing = await http.get("/api/messages/999999")
        empty = await http.post("/api/messages", json={"text": ""})
    assert created.status_code == 201
    assert [m["text"] for m in listed.json()] == ["A new one", "Hello from FastAPI"]
    assert found.json() == created.json()
    assert missing.status_code == 404
    assert empty.status_code == 422
