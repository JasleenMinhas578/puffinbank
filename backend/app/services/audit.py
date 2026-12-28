"""The audit log writer. Every state-changing action calls this.

It runs on the caller's connection, inside the caller's transaction, so the
audit row commits or rolls back together with the change it describes.
"""
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from app.security import CurrentUser


def write_audit(
    conn: psycopg.Connection,
    actor: CurrentUser,
    action: str,
    target_type: str,
    target_id: Any,
    detail: dict | None = None,
    via_agent: bool = False,
) -> None:
    conn.execute(
        """
        INSERT INTO audit_log (actor_id, actor_role, action, target_type, target_id, via_agent, detail)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (actor.id, actor.role, action, target_type, str(target_id), via_agent, Jsonb(detail or {})),
    )
