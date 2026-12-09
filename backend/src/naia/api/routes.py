"""The API's routes. The visor needs one: everything it shows comes from /api/overview."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from .. import __version__
from ..actions import ActionLog
from ..approve import ActionProblem, Approved, approve_design
from ..github import Runner, run_gh
from ..observability import deployed_commit
from ..overview import Overview, OverviewService
from ..projects import Project, Repo
from .guard import require_owner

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


def get_action_log(request: Request) -> ActionLog:
    """The record of what NaIA did for the owner (actions.py)."""
    log: ActionLog = request.app.state.actions
    return log


def get_runner() -> Runner:
    """How NaIA runs the GitHub CLI; tests put a recording stand-in in its place."""
    return run_gh


def _project(service: OverviewService, repo: str) -> Project:
    project = service.project(repo)
    if project is None:
        raise HTTPException(404, "This repository is not in your list of projects.")
    return project


class Approval(BaseModel):
    repo: Repo
    pull: int = Field(gt=0)
    #: The commit the visor showed: the approval is for it and no other.
    head: str = Field(pattern=r"^[0-9a-f]{40}$")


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


@router.post("/approve", tags=["actions"], dependencies=[Depends(require_owner)])
async def approve(
    body: Approval,
    service: Annotated[OverviewService, Depends(get_overview_service)],
    log: Annotated[ActionLog, Depends(get_action_log)],
    run: Annotated[Runner, Depends(get_runner)],
) -> Approved:
    """Approve a visible change at the commit the owner saw, and merge it.

    409 when the pull request is no longer green and waiting at the gate, or has a newer commit;
    502 when GitHub refused. Either way `detail` is one plain sentence.
    """
    project = _project(service, body.repo)
    try:
        approved = await approve_design(
            project,
            body.pull,
            body.head,
            fetch=service.fresh,
            run=run,
            log=log,
            clock=service.clock,
        )
    except ActionProblem as problem:
        raise HTTPException(problem.status, problem.message) from problem
    finally:
        service.forget(body.repo)
    return approved
