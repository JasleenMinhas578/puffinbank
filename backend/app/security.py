"""Password hashing and login tokens.

Passwords: bcrypt, a deliberately slow one-way hash with a random salt per
password. We store only the hash, so a leaked database does not leak passwords.

Tokens: a JWT is a small signed JSON document. The server signs it with
JWT_SECRET at login, and on later requests checks the signature instead of
looking up a session. It carries the user's ID and role and expires.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import bcrypt
import jwt

from app.config import get_settings
from app.errors import NotAuthenticated

ALGORITHM = "HS256"


@dataclass(frozen=True)
class CurrentUser:
    """Who is making this request. Passed to every service function."""

    id: UUID
    role: str
    # True when the person verified with a PIN, not a password. They can look and freeze a card,
    # but moving money needs the full login.
    limited: bool = False
    # The token's own id and expiry, so logging out can cancel exactly this token.
    token_id: str | None = None
    expires: datetime | None = None


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        return False


def create_token(user_id: UUID, role: str, limited: bool = False, minutes: int | None = None) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=minutes or settings.token_minutes),
        "jti": uuid4().hex,
    }
    if limited:
        payload["limited"] = True
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def read_token(token: str) -> CurrentUser:
    try:
        payload = jwt.decode(token, get_settings().jwt_secret, algorithms=[ALGORITHM], options={"require": ["exp", "sub", "jti"]})
        return CurrentUser(id=UUID(payload["sub"]), role=payload["role"], limited=payload.get("limited") is True,
                           token_id=str(payload["jti"]), expires=datetime.fromtimestamp(payload["exp"], timezone.utc))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise NotAuthenticated("Your session is missing or has expired. Log in again.")
