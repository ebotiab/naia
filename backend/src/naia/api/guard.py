"""Who may change things through the API: the owner's own visor, and nobody else.

NaIA acts with the owner's logins, and a browser will send a request to 127.0.0.1 for any page
that asks. So a route that changes something wants two proofs that the visor sent it:

- the token of this start of the API, which only the visor can read: `GET /api/session` refuses
  any other page (`only_the_visor`), and the visor's dev server grants no cross-origin reading
  (frontend/vite.config.ts, `cors: false`);
- an `Origin` that is the visor's, when the browser sends one.

A custom header also makes the browser ask permission first (a preflight), which this API never
grants to another origin.
"""

import hmac
from typing import Annotated

from fastapi import Header, HTTPException, Request

from ..settings import get_settings


async def require_owner(
    request: Request,
    x_naia_token: Annotated[str, Header()] = "",
    origin: Annotated[str | None, Header()] = None,
) -> None:
    """403 unless the request carries this start's token and comes from the visor."""
    token: str = request.app.state.owner_token
    known = bool(x_naia_token) and hmac.compare_digest(x_naia_token.encode(), token.encode())
    from_visor = origin is None or origin in get_settings().visor_origins
    if not (known and from_visor):
        raise HTTPException(403, "Only NaIA's own screen can do this.")


async def only_the_visor(
    origin: Annotated[str | None, Header()] = None,
    sec_fetch_site: Annotated[str | None, Header()] = None,
) -> None:
    """403 to a browser page that is not the visor: it must not read the token.

    A browser says where a request comes from: `Origin` on a cross-origin one, and
    `Sec-Fetch-Site` on every one. Another port of localhost (a dev server of another project)
    is "same-site" and still another page, so only `same-origin` and `none` (the address bar)
    pass. A request with neither header is not a browser's: curl, a script of the owner's.
    """
    foreign = origin is not None and origin not in get_settings().visor_origins
    elsewhere = sec_fetch_site is not None and sec_fetch_site not in ("same-origin", "none")
    if foreign or elsewhere:
        raise HTTPException(403, "Only NaIA's own screen can do this.")
