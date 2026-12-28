"""Login."""
import psycopg

from app.errors import NotAuthenticated, NotFound
from app.security import CurrentUser, create_token, hash_password, verify_password

# Checked when the email is unknown, so a wrong email takes as long to reject
# as a wrong password and the response time does not reveal which emails exist.
_DUMMY_HASH = hash_password("not-a-real-password")

_PUBLIC_COLUMNS = "id, email, full_name, role"


def login(conn: psycopg.Connection, email: str, password: str) -> dict:
    row = conn.execute(
        "SELECT id, email, full_name, role, password_hash FROM users WHERE email = %s",
        (email.strip().lower(),),
    ).fetchone()
    password_ok = verify_password(password, row["password_hash"] if row else _DUMMY_HASH)
    if row is None or not password_ok:
        raise NotAuthenticated("That email and password do not match.")
    return {
        "access_token": create_token(row["id"], row["role"]),
        "token_type": "bearer",
        "user": {k: row[k] for k in ("id", "email", "full_name", "role")},
    }


def get_me(conn: psycopg.Connection, user: CurrentUser) -> dict:
    row = conn.execute(f"SELECT {_PUBLIC_COLUMNS} FROM users WHERE id = %s", (user.id,)).fetchone()
    if row is None:
        raise NotFound("User not found.")
    return row
