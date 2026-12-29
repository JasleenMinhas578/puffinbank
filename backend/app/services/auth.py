"""Login."""
import psycopg

from app.errors import NotAuthenticated, NotFound
from app.security import CurrentUser, create_token, hash_password, verify_password

# Checked when the email is unknown, so a wrong email takes as long to reject
# as a wrong password and the response time does not reveal which emails exist.
_DUMMY_HASH = hash_password("not-a-real-password")

_PUBLIC_COLUMNS = "id, email, full_name, role"


MAX_FAILED_LOGINS = 5


# Failed logins for unknown emails are logged too, but only up to this many per 15 minutes in total,
# so nobody can flood the append-only audit log by guessing made-up addresses.
MAX_UNKNOWN_FAILURES = 100


def login(conn: psycopg.Connection, email: str, password: str) -> dict:
    with conn.transaction():
        # One attempt per email at a time, so a parallel burst cannot slip past the count below.
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (email.strip().lower()[:200],))
        result = _login(conn, email, password)
    # Raised after the transaction, so the failure row above is kept.
    if result is None:
        raise NotAuthenticated("That email and password do not match.")
    return result


def _login(conn: psycopg.Connection, email: str, password: str) -> dict | None:
    # Lockout: after 5 wrong passwords in 15 minutes, this email must wait. Checked before the
    # password, so a locked account cannot be guessed at even with the right answer.
    recent = conn.execute(
        "SELECT count(*) AS n FROM audit_log WHERE action = 'login.failed' AND target_type = 'user' AND target_id = %s AND created_at > now() - interval '15 minutes'",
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
        noise = row is None and conn.execute(
            "SELECT count(*) AS n FROM audit_log WHERE action = 'login.failed' AND actor_id IS NULL AND created_at > now() - interval '15 minutes'"
        ).fetchone()["n"] >= MAX_UNKNOWN_FAILURES
        if not noise:
            conn.execute(
                "INSERT INTO audit_log (actor_id, actor_role, action, target_type, target_id) VALUES (%s, %s, 'login.failed', 'user', %s)",
                (row["id"] if row else None, row["role"] if row else "unknown", email.strip().lower()[:200]),
            )
        return None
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


# PIN verification, used by the public support chat ------------------------------------------------
MAX_FAILED_PINS = 3
MAX_FAILED_PINS_A_DAY = 6
PIN_SESSION_MINUTES = 10


def verify_pin(conn: psycopg.Connection, email: str, pin: str) -> dict:
    """A customer proves who they are with a PIN and gets a short, limited session.

    A PIN is a weak secret (10,000 possibilities), so it buys less than a password:
    three wrong tries lock it for 15 minutes and six in a day lock it until tomorrow, the session lasts ten minutes, and it cannot move money.
    The PIN goes from the form straight to this check. It never passes through a model.
    """
    email = email.strip().lower()[:200]
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (email,))
        tries = conn.execute(
            "SELECT count(*) FILTER (WHERE created_at > now() - interval '15 minutes') AS recent, count(*) AS today "
            "FROM audit_log WHERE action = 'login.failed' AND target_type = 'pin' AND target_id = %s "
            "AND created_at > now() - interval '24 hours'", (email,),
        ).fetchone()
        # Two limits. The short one stops a quick burst; the daily one stops slow guessing, which
        # would otherwise walk through all 10,000 PINs in about a month.
        if tries["recent"] >= MAX_FAILED_PINS or tries["today"] >= MAX_FAILED_PINS_A_DAY:
            raise NotAuthenticated("Too many wrong PINs. For safety, PIN verification is locked. Log in with your password instead.")
        row = conn.execute(
            "SELECT id, email, full_name, role, pin_hash FROM users WHERE email = %s AND role = 'customer'", (email,),
        ).fetchone()
        pin_ok = verify_password(pin, (row["pin_hash"] if row and row["pin_hash"] else None) or _DUMMY_HASH)
        ok = row is not None and row["pin_hash"] is not None and pin_ok
        if not ok:
            # Unknown emails are counted too, so the lock looks the same whether or not the customer
            # exists. Capped in total, like failed logins, so the log cannot be flooded.
            noise = row is None and conn.execute(
                "SELECT count(*) AS n FROM audit_log WHERE action = 'login.failed' AND actor_id IS NULL AND created_at > now() - interval '15 minutes'"
            ).fetchone()["n"] >= MAX_UNKNOWN_FAILURES
            if not noise:
                conn.execute(
                    "INSERT INTO audit_log (actor_id, actor_role, action, target_type, target_id) VALUES (%s, %s, 'login.failed', 'pin', %s)",
                    (row["id"] if row else None, row["role"] if row else "unknown", email),
                )
    if not ok:
        raise NotAuthenticated("That email and PIN do not match.")
    return {
        "access_token": create_token(row["id"], row["role"], limited=True, minutes=PIN_SESSION_MINUTES),
        "token_type": "bearer",
        "user": {k: row[k] for k in ("id", "email", "full_name", "role")},
    }
