"""FastAPI dependencies shared by the routers."""
import hashlib
import hmac

from fastapi import Depends, Header, Request

from app.config import get_settings
from app.db import get_conn
from app.errors import NotAuthenticated
from app.security import CurrentUser, read_token


def get_current_user(authorization: str | None = Header(default=None), conn=Depends(get_conn)) -> CurrentUser:
    """Read the `Authorization: Bearer <token>` header, verify the token, and refuse one that was logged out."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise NotAuthenticated("Log in to continue.")
    user = read_token(authorization[7:].strip())
    if conn.execute("SELECT 1 FROM revoked_tokens WHERE jti = %s", (user.token_id,)).fetchone():
        raise NotAuthenticated("You logged out of this session. Log in again.")
    return user


def get_visitor(request: Request) -> str:
    """A stable, anonymous id for whoever is asking, used for per-visitor limits.

    The Next.js server calls this API on the visitor's behalf, so it passes the visitor's address
    along. That header is believed only together with the shared key; anyone else is identified
    by the address their own request came from. Only a keyed hash is stored, never the address.
    """
    settings, headers = get_settings(), request.headers
    address = None
    if settings.frontend_key and hmac.compare_digest(headers.get("x-frontend-key", ""), settings.frontend_key):
        address = headers.get("x-visitor-ip")
    address = (address or headers.get("x-real-ip") or headers.get("x-forwarded-for", "").split(",")[0].strip()
               or (request.client.host if request.client else "") or "unknown")
    return hashlib.sha256(f"{settings.jwt_secret}:{address}".encode()).hexdigest()[:16]
