"""Who may change things through the API: the owner's own visor, and nobody else.

NaIA acts with the owner's logins, and a browser will send a request to 127.0.0.1 for any page
that asks. So a route that changes something wants two proofs that the visor sent it:

- the token of this start of the API, which only a page of the visor's own origin can read
  (`GET /api/session`; another site gets no CORS permission to read the answer);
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
