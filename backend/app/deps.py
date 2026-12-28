"""FastAPI dependencies shared by the routers."""
from fastapi import Header

from app.errors import NotAuthenticated
from app.security import CurrentUser, read_token


def get_current_user(authorization: str | None = Header(default=None)) -> CurrentUser:
    """Read the `Authorization: Bearer <token>` header and verify the token."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise NotAuthenticated("Log in to continue.")
    return read_token(authorization[7:].strip())
