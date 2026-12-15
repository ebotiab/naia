"""Every route lives under /api, so the visor and the API can share an address."""

import asyncio
import contextlib
import secrets
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import logfire
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .. import __version__
from ..actions import ActionLog
from ..github import run_gh
from ..observability import configure_logfire, instrument_api
from ..overview import OverviewService
from ..settings import get_settings
from ..shots import ShotStore
from ..version import VersionService
from . import routes
from .visor import BUILT, Visor


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    # One record per start: tells from when this version serves, even if nobody called it yet.
    logfire.info("api started")
    # The installed copy keeps up with main by itself (version.py); a working copy does nothing.
    version: VersionService = app.state.version
    keeping_up = asyncio.create_task(version.keep_up()) if version.auto else None
    yield
    if keeping_up is not None:
        keeping_up.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await keeping_up


async def no_store_by_default(request: Request, call_next: RequestResponseEndpoint) -> Response:
    """Responses carry `Cache-Control: no-store` unless their route sets `Cache-Control` itself.

    A cache between the API and its clients must never keep a response that depends on who asked and serve it to someone else. A route
    whose data is public and may be cached sets the header itself, e.g. `public, max-age=60`.
    """
    response = await call_next(request)
    response.headers.setdefault("Cache-Control", "no-store")
    return response


#: The only names this API answers to. NaIA acts with the owner's logins (GitHub now, the coding
#: agents later), so a page on another site that points a name of its own at this Mac must not
#: reach it. `make dev` binds the API to 127.0.0.1; this refuses any other `Host` as well.
LOCAL_HOSTS = ["127.0.0.1", "localhost"]


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logfire(settings)
    app = FastAPI(
        title="NaIA API",
        version=__version__,
        description="A cockpit to direct AI coding agents across your projects.",
        lifespan=lifespan,
        # No pages of the API's own: FastAPI's load their scripts from a CDN, on an address where
        # a script can read the owner's token (api/guard.py). The contract is backend/openapi.json.
        docs_url=None,
        redoc_url=None,
    )
    instrument_api(app)
    app.state.actions = ActionLog(settings.data_file)
    app.state.overview = OverviewService(settings.projects_file, log=app.state.actions, run=run_gh)
    app.state.shots = ShotStore(settings.shots_folder)
    app.state.version = VersionService(
        settings.install_folder, log=app.state.actions, auto=settings.auto_update
    )
    # New at every start: what the visor must show to change anything (api/guard.py).
    app.state.owner_token = secrets.token_urlsafe(32)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=LOCAL_HOSTS)
    app.add_middleware(BaseHTTPMiddleware, dispatch=no_store_by_default)
    app.include_router(routes.router, prefix="/api")
    if settings.install_folder is not None:
        # After the API's routes: the visor answers only what is not one of them.
        app.mount("/", Visor(settings.install_folder.expanduser() / BUILT), name="visor")
    return app


app = create_app()
