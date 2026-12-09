"""The API's routes. The visor needs one: everything it shows comes from /api/overview."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from .. import __version__
from ..observability import deployed_commit
from ..overview import Overview, OverviewService

router = APIRouter()


class Health(BaseModel):
    status: str
    version: str
    commit: str | None


class Session(BaseModel):
    #: What the visor sends back as `X-NaIA-Token` to change anything (guard.py).
    token: str


def get_overview_service(request: Request) -> OverviewService:
    """The app's one OverviewService (api/main.py creates it); tests put their own in its place."""
    service: OverviewService = request.app.state.overview
    return service


@router.get("/healthz", tags=["system"])
async def healthz() -> Health:
    """Liveness check: it reads nothing."""
    return Health(status="ok", version=__version__, commit=deployed_commit())


@router.get("/session", tags=["system"])
async def session(request: Request) -> Session:
    """The token of this start of the API. Only a page of the visor's own origin can read it."""
    return Session(token=request.app.state.owner_token)


@router.get("/overview", tags=["overview"])
async def overview(
    service: Annotated[OverviewService, Depends(get_overview_service)], refresh: bool = False
) -> Overview:
    """Every project with its tasks, from GitHub. `refresh` skips the few seconds NaIA keeps an answer.

    It answers 200 even when a project, or the list of projects, cannot be read: each carries its
    own `problem`, so the rest still shows.
    """
    return await service.overview(refresh=refresh)
