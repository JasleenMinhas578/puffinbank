"""Login."""
import psycopg

from app.errors import NotAuthenticated, NotFound
from app.security import CurrentUser, create_token, hash_password, verify_password

# Checked when the email is unknown, so a wrong email takes as long to reject
# as a wrong password and the response time does not reveal which emails exist.
_DUMMY_HASH = hash_password("not-a-real-password")

_PUBLIC_COLUMNS = "id, email, full_name, role"


MAX_FAILED_LOGINS = 5


def login(conn: psycopg.Connection, email: str, password: str) -> dict:
    # Lockout: after 5 wrong passwords in 15 minutes, this email must wait. Checked before the
    # password, so a locked account cannot be guessed at even with the right answer.
    recent = conn.execute(
        "SELECT count(*) AS n FROM audit_log WHERE action = 'login.failed' AND target_id = %s AND created_at > now() - interval '15 minutes'",
        (email.strip().lower()[:200],),
    ).fetchone()["n"]
    if recent >= MAX_FAILED_LOGINS:
        raise NotAuthenticated("Too many wrong passwords. For safety this login is locked for 15 minutes.")
    row = conn.execute(
        "SELECT id, email, full_name, role, password_hash FROM users WHERE email = %s",
        (email.strip().lower(),),
    ).fetchone()
    password_ok = verify_password(password, row["password_hash"] if row else _DUMMY_HASH)
    if row is None or not password_ok:
        # A failed login is worth an admin's attention when it repeats. The password is never logged.
        conn.execute(
            "INSERT INTO audit_log (actor_id, actor_role, action, target_type, target_id) VALUES (%s, %s, 'login.failed', 'user', %s)",
            (row["id"] if row else None, row["role"] if row else "unknown", email.strip().lower()[:200]),
        )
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
