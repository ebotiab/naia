"""The API's routes. The visor reads /api/overview for everything but a change's pictures (/api/shots)."""

import secrets
from collections.abc import AsyncGenerator
from typing import Annotated, Self

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StringConstraints, model_validator

from .. import __version__
from ..actions import ActionLog, Launched, Told
from ..approve import ActionProblem, Approved, approve_design
from ..ask import MOST, Asked, ask_claude
from ..codex import Cli, LocalCodex, launch_codex
from ..github import GitHubProblem, Runner, run_gh
from ..launch import SecretReader, fire_claude, launch_claude, read_keychain
from ..observability import deployed_commit
from ..overview import Overview, OverviewService
from ..projects import Project, Repo
from ..questions import OPTION, Kind
from ..reply import Replied, Tell, reply_to_question, tell_again
from ..sessions import SessionView, list_sessions
from ..shots import ShotSet, ShotsProblem, ShotStore, Side
from ..tell import Sender, send_to_session, tell_session
from ..version import Version, VersionService
from .guard import only_the_visor, require_owner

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


def get_shot_store(request: Request) -> ShotStore:
    """The screenshots NaIA holds on this Mac (shots.py)."""
    store: ShotStore = request.app.state.shots
    return store


def get_version_service(request: Request) -> VersionService:
    """Which NaIA runs here and what is newer (version.py); tests put their own in its place."""
    service: VersionService = request.app.state.version
    return service


def get_runner() -> Runner:
    """How NaIA runs the GitHub CLI; tests put a recording stand-in in its place."""
    return run_gh


def _project(service: OverviewService, repo: str) -> Project:
    project = service.project(repo)
    if project is None:
        raise HTTPException(404, "This repository is not in your list of projects.")
    return project


def get_secret_reader() -> SecretReader:
    """How NaIA reads the Keychain; tests put a stand-in in its place."""
    return read_keychain


async def get_fire_client() -> AsyncGenerator[httpx.AsyncClient]:
    """The HTTP client of one launch. It follows no redirect: the token goes to one address."""
    async with httpx.AsyncClient(follow_redirects=False) as client:
        yield client


def get_codex() -> Cli:
    """NaIA's own copy of Codex; tests put a stand-in in its place. The real one never runs there."""
    return LocalCodex()


def get_sender() -> Sender:
    """How NaIA writes to a Claude cloud session; tests put a stand-in in its place."""
    return send_to_session


class Launch(BaseModel):
    repo: Repo
    issue: int = Field(gt=0)


class Approval(BaseModel):
    repo: Repo
    pull: int = Field(gt=0)
    #: The commit the visor showed: the approval is for it and no other.
    head: str = Field(pattern=r"^[0-9a-f]{40}$")


#: Text a person types and nothing else: no control characters but line breaks and tabs. A NUL
#: cannot even be handed to `gh`.
_TYPED = r"^[^\x00-\x08\x0b\x0c\x0e-\x1f\x7f]*$"


class Wish(BaseModel):
    repo: Repo
    #: What the owner wants, in his own words: it becomes the issue's body as it is.
    text: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MOST, pattern=_TYPED),
    ]
    #: He wants to see the plan and approve it before any code.
    plan: bool = False


class Answer(BaseModel):
    """The owner's answer to the question a parked task shows."""

    repo: Repo
    issue: int = Field(gt=0)
    #: The question the visor showed (its comment's number): the answer is to it and no other.
    question: int = Field(gt=0)
    #: The seal of that question as the visor showed it: the answer is to those words.
    seal: str = Field(pattern=r"^[0-9a-f]{16}$")
    #: The option he chose, in the words the visor showed; None when he only wrote.
    option: Annotated[str, StringConstraints(min_length=1, max_length=OPTION)] | None = None
    #: His own words; may be empty when he chose an option.
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, max_length=MOST, pattern=_TYPED)
    ] = ""
    #: He approves the plan the card shows, or passes the change of a review that was not
    #: settled. A plain question cannot be approved.
    approve: bool = False
    #: For a review he passes: the commit the visor showed. NaIA passes that one and no other.
    head: str | None = Field(default=None, pattern=r"^[0-9a-f]{40}$")

    @model_validator(mode="after")
    def says_something(self) -> Self:
        if self.option is None and not self.text and not self.approve:
            raise ValueError("An answer chooses an option, approves a plan, or says something.")
        return self


class TellAgain(BaseModel):
    repo: Repo
    issue: int = Field(gt=0)


class UpdateTo(BaseModel):
    #: The commit the visor showed as newer: NaIA becomes that one and no other.
    to: str = Field(pattern=r"^[0-9a-f]{40}$")


#: A commit, written in full: a set of screenshots belongs to one and to no other.
Head = Annotated[str, Query(pattern=r"^[0-9a-f]{40}$")]


@router.get("/healthz", tags=["system"])
async def healthz() -> Health:
    """Liveness check: it reads nothing."""
    return Health(status="ok", version=__version__, commit=deployed_commit())


@router.get("/session", tags=["system"], dependencies=[Depends(only_the_visor)])
async def session(request: Request) -> Session:
    """The token of this start of the API, for the visor and for no other page (guard.py)."""
    return Session(token=request.app.state.owner_token)


@router.get("/version", tags=["system"])
async def version(service: Annotated[VersionService, Depends(get_version_service)]) -> Version:
    """Which commit this NaIA runs and what `main` has since.

    `installed` is false for a working copy (`make dev`), which never updates itself. `update` is
    the update that is running, or the last one when it did not finish.
    """
    return await service.version()


@router.post("/update", tags=["actions"], dependencies=[Depends(require_owner)], status_code=202)
async def update(
    body: UpdateTo, service: Annotated[VersionService, Depends(get_version_service)]
) -> Version:
    """Bring a newer version of NaIA, at the commit the owner was shown, and start it.

    It answers at once: the update takes about a minute and NaIA then starts again by itself, so
    the visor asks `/api/version` until the commit changes. 409 with one plain sentence in
    `detail` when this is a working copy, an update is already running, or `main` no longer has
    that commit ahead.
    """
    try:
        return await service.update(body.to)
    except ActionProblem as problem:
        raise HTTPException(problem.status, problem.message) from problem


@router.get("/overview", tags=["overview"])
async def overview(
    service: Annotated[OverviewService, Depends(get_overview_service)], refresh: bool = False
) -> Overview:
    """Every project with its tasks, from GitHub. `refresh` skips the few seconds NaIA keeps an answer.

    It answers 200 even when a project, or the list of projects, cannot be read: each carries its
    own `problem`, so the rest still shows.
    """
    return await service.overview(refresh=refresh)


@router.get("/sessions", tags=["overview"], dependencies=[Depends(only_the_visor)])
async def sessions(
    service: Annotated[OverviewService, Depends(get_overview_service)],
    log: Annotated[ActionLog, Depends(get_action_log)],
) -> list[SessionView]:
    """The Claude sessions and Codex tasks NaIA launched, newest first, with whether each is still working.

    The status is read off each session's task on the board, from GitHub. Links to the owner's
    sessions: only the visor's own page may read them.
    """
    return list_sessions(log, await service.overview(), service.clock())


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


@router.post("/launch", tags=["actions"], dependencies=[Depends(require_owner)])
async def launch(
    body: Launch,
    service: Annotated[OverviewService, Depends(get_overview_service)],
    log: Annotated[ActionLog, Depends(get_action_log)],
    read_secret: Annotated[SecretReader, Depends(get_secret_reader)],
    client: Annotated[httpx.AsyncClient, Depends(get_fire_client)],
) -> Launched:
    """Start a Claude cloud session on an approved issue that nobody took.

    409 when the task is not waiting to be started, was launched a moment ago, or the project has
    no routine; 502 when Claude refused or did not answer. `detail` is one plain sentence.
    """
    project = _project(service, body.repo)
    try:
        return await launch_claude(
            project,
            body.issue,
            fetch=service.fresh,
            secrets=read_secret,
            http=client,
            log=log,
            clock=service.clock,
            new_code=lambda: secrets.token_hex(4),
        )
    except ActionProblem as problem:
        raise HTTPException(problem.status, problem.message) from problem


@router.post("/launch-codex", tags=["actions"], dependencies=[Depends(require_owner)])
async def launch_in_codex(
    body: Launch,
    service: Annotated[OverviewService, Depends(get_overview_service)],
    log: Annotated[ActionLog, Depends(get_action_log)],
    cli: Annotated[Cli, Depends(get_codex)],
) -> Launched:
    """Start a Codex cloud task on an approved light or standard issue that nobody took.

    409 when the task is not waiting to be started, was launched a moment ago, is not one Codex
    takes, the project is not set up for Codex, or NaIA's copy of Codex cannot launch; 502 when
    Codex refused the task or NaIA cannot tell whether it started. `detail` is one plain sentence.
    """
    project = _project(service, body.repo)
    try:
        return await launch_codex(
            project,
            body.issue,
            fetch=service.fresh,
            cli=cli,
            log=log,
            clock=service.clock,
            new_code=lambda: secrets.token_hex(4),
        )
    except ActionProblem as problem:
        raise HTTPException(problem.status, problem.message) from problem
    finally:
        service.forget(body.repo)


@router.post("/ask", tags=["actions"], dependencies=[Depends(require_owner)])
async def ask(
    body: Wish,
    service: Annotated[OverviewService, Depends(get_overview_service)],
    log: Annotated[ActionLog, Depends(get_action_log)],
    run: Annotated[Runner, Depends(get_runner)],
    read_secret: Annotated[SecretReader, Depends(get_secret_reader)],
    client: Annotated[httpx.AsyncClient, Depends(get_fire_client)],
) -> Asked:
    """Make a task of the owner's own words and start a Claude cloud session on it.

    The words become an issue of the project, approved and marked as a request. `launched` is
    the session; when it did not start, `problem` says why and the task waits on the board.
    409 when the project has no routine or the same words were sent a moment ago; 502 when
    GitHub did not take the issue. `detail` is one plain sentence.
    """
    project = _project(service, body.repo)

    async def fire(issue: int) -> Launched:
        return await fire_claude(
            project,
            issue,
            secrets=read_secret,
            http=client,
            log=log,
            clock=service.clock,
            new_code=lambda: secrets.token_hex(4),
        )

    try:
        return await ask_claude(
            project, body.text, plan=body.plan, run=run, fire=fire, log=log, clock=service.clock
        )
    except ActionProblem as problem:
        raise HTTPException(problem.status, problem.message) from problem
    finally:
        service.forget(body.repo)


def _teller(
    project: Project, issue: int, send: Sender, log: ActionLog, service: OverviewService
) -> Tell:
    """Tells the session of that issue, with everything but the question filled in."""

    async def tell(question: int, comment: int, session: str | None, kind: Kind) -> Told:
        return await tell_session(
            project,
            issue,
            question,
            comment,
            session,
            kind=kind,
            send=send,
            log=log,
            clock=service.clock,
        )

    return tell


@router.post("/reply", tags=["actions"], dependencies=[Depends(require_owner)])
async def reply(
    body: Answer,
    service: Annotated[OverviewService, Depends(get_overview_service)],
    log: Annotated[ActionLog, Depends(get_action_log)],
    run: Annotated[Runner, Depends(get_runner)],
    send: Annotated[Sender, Depends(get_sender)],
) -> Replied:
    """Answer the question of a session that parked its task, and tell the session.

    The answer becomes a comment of the owner's on the issue. `told` says what came of telling
    the session; the answer is written whatever it says. 409 when the task no longer waits, the
    session asked something else, the question was answered or reworded; 502 when
    GitHub did not take the comment or did not answer. `detail` is one plain sentence.
    """
    project = _project(service, body.repo)
    try:
        return await reply_to_question(
            project,
            body.issue,
            body.question,
            body.seal,
            body.option,
            body.text,
            approve=body.approve,
            head=body.head,
            fetch=service.fresh,
            run=run,
            tell=_teller(project, body.issue, send, log, service),
            log=log,
            clock=service.clock,
        )
    except ActionProblem as problem:
        raise HTTPException(problem.status, problem.message) from problem
    finally:
        service.forget(body.repo)


@router.post("/tell", tags=["actions"], dependencies=[Depends(require_owner)])
async def tell(
    body: TellAgain,
    service: Annotated[OverviewService, Depends(get_overview_service)],
    log: Annotated[ActionLog, Depends(get_action_log)],
    run: Annotated[Runner, Depends(get_runner)],
    send: Annotated[Sender, Depends(get_sender)],
) -> Told:
    """Tell a task's session once more that the owner answered its question.

    For an answer the session did not hear of: his login for Claude's cloud sessions had run
    out, or no answer came. 409 when the task does not wait on an answered question, the answer
    on the issue is not his own, or the session was told a moment ago. `detail` is one plain
    sentence.
    """
    project = _project(service, body.repo)
    try:
        return await tell_again(
            project,
            body.issue,
            fetch=service.fresh,
            run=run,
            tell=_teller(project, body.issue, send, log, service),
            log=log,
            clock=service.clock,
        )
    except ActionProblem as problem:
        raise HTTPException(problem.status, problem.message) from problem
    finally:
        service.forget(body.repo)


@router.get("/shots", tags=["shots"], dependencies=[Depends(only_the_visor)])
async def shots(
    repo: Annotated[Repo, Query()],
    head: Head,
    service: Annotated[OverviewService, Depends(get_overview_service)],
    store: Annotated[ShotStore, Depends(get_shot_store)],
) -> ShotSet:
    """The screens a commit of a pull request changed, from the screenshots its project took.

    `state` is `none` when the project sent none for this commit. The first call for a commit
    brings them from GitHub and can take a few seconds. 502 with one plain sentence in `detail`
    when GitHub cannot be read or what the project sent cannot be used.
    """
    _project(service, repo)
    try:
        return await store.find(repo, head)
    except ShotsProblem as problem:
        raise HTTPException(502, problem.message) from problem
    except GitHubProblem as problem:
        raise HTTPException(502, str(problem)) from problem


@router.get(
    "/shots/image",
    tags=["shots"],
    dependencies=[Depends(only_the_visor)],
    response_class=FileResponse,
    responses={200: {"content": {"image/png": {}}, "description": "The picture."}},
)
async def shot_image(
    repo: Annotated[Repo, Query()],
    head: Head,
    screen: Annotated[int, Query(ge=0)],
    side: Side,
    service: Annotated[OverviewService, Depends(get_overview_service)],
    store: Annotated[ShotStore, Depends(get_shot_store)],
) -> FileResponse:
    """One picture of a set that `/api/shots` returned: a screen, before or after.

    404 when NaIA does not hold it. The pictures show the owner's projects: only the visor's own
    page may load them, and the browser is told so too.
    """
    _project(service, repo)
    file = store.picture(repo, head, screen, side)
    if file is None:
        raise HTTPException(404, "NaIA does not hold this picture.")
    return FileResponse(
        file,
        media_type="image/png",
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cross-Origin-Resource-Policy": "same-origin",
        },
    )
