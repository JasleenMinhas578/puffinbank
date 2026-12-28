"""The admin's read-only view of the audit log."""
import psycopg

from app.errors import Forbidden
from app.security import CurrentUser


def list_audit(conn: psycopg.Connection, user: CurrentUser, limit: int = 100) -> list[dict]:
    if user.role != "admin":
        raise Forbidden("Only an admin can read the audit log.")
    return conn.execute(
        """
        SELECT al.id, al.created_at, al.actor_role, al.action, al.target_type, al.target_id,
               al.via_agent, al.detail, u.full_name AS actor_name
        FROM audit_log al LEFT JOIN users u ON u.id = al.actor_id
        ORDER BY al.created_at DESC LIMIT %s
        """,
        (max(1, min(limit, 500)),),
    ).fetchall()
