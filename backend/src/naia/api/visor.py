"""The built visor, served by the API itself: the installed copy lives at one address.

In `make dev` Vite serves the visor and this module is not used. The copy that `make install`
keeps running has no Vite: its visor is built once (`frontend/dist`) and served from here, next to
`/api`.
"""

from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

#: Where a copy of NaIA keeps its built visor.
BUILT = Path("frontend") / "dist"


class Visor(StaticFiles):
    """The visor's files, and its page for every address that is one of its screens.

    `/board` is a screen, not a file: the page answers there too, and its router shows the screen.
    An address under `/api` is never a screen: a route the API does not have stays a 404.
    """

    def __init__(self, folder: Path) -> None:
        super().__init__(directory=folder, html=True, check_dir=False)

    async def check_config(self) -> None:
        """Nothing to check: a copy whose visor is not built yet answers 404 until it is."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except HTTPException as problem:
            if problem.status_code != 404 or path == "api" or path.startswith("api/"):
                raise
            return await super().get_response("index.html", scope)
