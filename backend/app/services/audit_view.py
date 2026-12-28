"""The admin's read-only view: the audit log, and the red flags inside it."""
import psycopg

from app.errors import Forbidden, InvalidRequest
from app.security import CurrentUser

# Audit actions an admin should look at first. Each one means a control fired
# or a person said no. None of them means money was lost.
RED_FLAGS = (
    "transfer.held", "fraud_alert.rejected", "approval.rejected", "dispute.opened",
    "agent.tool_refused", "agent.reply_rejected", "login.failed",
)
# The filters on the audit page, each one a fixed condition. Never built from user text.
FILTERS = {
    "all": "true",
    "flags": "al.action = ANY(%(flags)s)",
    "assistant": "al.via_agent",
    "money": "al.action LIKE 'transfer.%%' OR al.action LIKE 'fraud_alert.%%' OR al.action = 'dispute.opened'",
    "cards": "al.action LIKE 'card.%%' OR al.action LIKE 'approval.%%'",
    "logins": "al.action = 'login.failed'",
}


def _require_admin(user: CurrentUser) -> None:
    if user.role != "admin":
        raise Forbidden("Only an admin can read the audit log.")


def list_audit(
    conn: psycopg.Connection, user: CurrentUser, limit: int = 100, show: str = "all",
    role: str = "", days: int = 0, q: str = "",
) -> list[dict]:
    _require_admin(user)
    if show not in FILTERS:
        raise InvalidRequest("Unknown audit filter.")
    if role not in ("", "customer", "employee", "admin", "unknown"):
        raise InvalidRequest("Unknown role.")
    # Search text is only ever a query parameter, never part of the SQL itself.
    return conn.execute(
        f"""
        SELECT al.id, al.created_at, al.actor_role, al.action, al.target_type, al.target_id,
               al.via_agent, al.detail, u.full_name AS actor_name,
               al.action = ANY(%(flags)s) AS red_flag
        FROM audit_log al LEFT JOIN users u ON u.id = al.actor_id
        WHERE ({FILTERS[show]})
          AND (%(role)s = '' OR al.actor_role = %(role)s)
          AND (%(days)s = 0 OR al.created_at > now() - make_interval(days => %(days)s))
          AND (%(q)s = '' OR u.full_name ILIKE %(like)s OR u.email ILIKE %(like)s
               OR al.action ILIKE %(like)s OR al.target_id ILIKE %(like)s)
        ORDER BY al.created_at DESC LIMIT %(limit)s
        """,
        {"flags": list(RED_FLAGS), "limit": max(1, min(limit, 500)), "role": role,
         "days": max(0, min(days, 365)), "q": q.strip(), "like": f"%{q.strip()}%"},
    ).fetchall()


def summary(conn: psycopg.Connection, user: CurrentUser) -> dict:
    """Counts for the last 30 days, plus the things waiting on a person right now."""
    _require_admin(user)
    flags = {
        row["action"]: row["n"]
        for row in conn.execute(
            "SELECT action, count(*) AS n FROM audit_log "
            "WHERE action = ANY(%s) AND created_at > now() - interval '30 days' GROUP BY action",
            (list(RED_FLAGS),),
        ).fetchall()
    }
    waiting = conn.execute(
        """
        SELECT (SELECT count(*) FROM fraud_alerts WHERE status = 'open') AS held_transfers,
               (SELECT count(*) FROM pending_approvals WHERE status = 'pending') AS unfreeze_requests,
               (SELECT count(*) FROM disputes WHERE status = 'open') AS open_disputes,
               (SELECT count(*) FROM cards WHERE status = 'frozen') AS frozen_cards
        """
    ).fetchone()
    # Several failed logins on one account in a short time is the pattern that matters.
    repeated_logins = conn.execute(
        """
        SELECT target_id AS email, count(*) AS attempts, max(created_at) AS last_attempt
        FROM audit_log
        WHERE action = 'login.failed' AND created_at > now() - interval '30 days'
        GROUP BY target_id, date_trunc('hour', created_at) HAVING count(*) >= 3
        ORDER BY max(created_at) DESC LIMIT 5
        """
    ).fetchall()
    models = conn.execute(
        """
        SELECT provider, model, count(*) AS calls, count(*) FILTER (WHERE NOT ok) AS failed,
               coalesce(round(avg(latency_ms) FILTER (WHERE ok)), 0)::int AS average_ms
        FROM llm_calls WHERE created_at > now() - interval '30 days'
        GROUP BY provider, model ORDER BY calls DESC
        """
    ).fetchall()
    return {"flags": flags, "waiting": waiting, "repeated_logins": repeated_logins, "models": models}
