"""Example routes. Replace /api/messages with your own; keep /api/healthz for the platform."""

import datetime as dt

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .. import __version__
from ..observability import deployed_commit

router = APIRouter()


class Health(BaseModel):
    status: str
    version: str
    commit: str | None


class Message(BaseModel):
    id: int
    text: str
    created_at: dt.datetime


class NewMessage(BaseModel):
    text: str = Field(min_length=1, max_length=280)


#: This project has no database: the example keeps its messages here, until the process restarts.
MESSAGES = [
    Message(id=1, text="Hello from FastAPI", created_at=dt.datetime(2026, 1, 1, tzinfo=dt.UTC))
]


@router.get("/healthz", tags=["system"])
async def healthz() -> Health:
    """Liveness check for the platform; it does not touch the database."""
    return Health(status="ok", version=__version__, commit=deployed_commit())


@router.get("/messages", tags=["messages"])
async def list_messages() -> list[Message]:
    """Messages from memory, newest first."""
    return MESSAGES[::-1]


@router.post("/messages", status_code=201, tags=["messages"])
async def create_message(new: NewMessage) -> Message:
    """Add a message."""
    message = Message(id=len(MESSAGES) + 1, text=new.text, created_at=dt.datetime.now(dt.UTC))
    MESSAGES.append(message)
    return message


@router.get("/messages/{message_id}", tags=["messages"])
async def get_message(message_id: int) -> Message:
    """One message; 404 when there is none with that id."""
    for message in MESSAGES:
        if message.id == message_id:
            return message
    raise HTTPException(404, "No such message.")
