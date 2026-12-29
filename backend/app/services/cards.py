"""Cards: freeze, unfreeze, and the request-to-unfreeze approval flow.

Freezing is safe to do immediately (it only reduces what a card can do).
Unfreezing is the risky direction, so a customer can only request it and an
employee decides.
"""
from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb

from app.errors import Conflict, Forbidden, InvalidRequest, NotFound
from app.security import CurrentUser
from app.services.audit import write_audit

_CARD_SQL = """
    SELECT c.id, c.last4, c.status, a.account_number, a.user_id
    FROM cards c JOIN accounts a ON a.id = c.account_id
"""


def get_card_for(conn: psycopg.Connection, user: CurrentUser, card_id: UUID, lock: bool = False) -> dict:
    """The card, if this caller may act on it. Customers only ever find their own."""
    suffix = " FOR UPDATE OF c" if lock else ""
    if user.role == "customer":
        row = conn.execute(_CARD_SQL + " WHERE c.id = %s AND a.user_id = %s" + suffix, (card_id, user.id)).fetchone()
    elif user.role == "employee":
        row = conn.execute(_CARD_SQL + " WHERE c.id = %s" + suffix, (card_id,)).fetchone()
    else:
        raise Forbidden("Your role cannot manage cards.")
    if row is None:
        raise NotFound("Card not found.")
    return row


def find_own_card_by_last4(conn: psycopg.Connection, user: CurrentUser, last4: str) -> dict:
    """Used by the assistant, where a customer names a card by its last four digits."""
    rows = conn.execute(_CARD_SQL + " WHERE c.last4 = %s AND a.user_id = %s", (last4.strip(), user.id)).fetchall()
    if len(rows) != 1:
        raise NotFound("You have no card ending in those digits.")
    return rows[0]


def freeze_card(conn: psycopg.Connection, user: CurrentUser, card_id: UUID, via_agent: bool = False) -> dict:
    with conn.transaction():
        card = get_card_for(conn, user, card_id, lock=True)
        if card["status"] != "frozen":
            conn.execute("UPDATE cards SET status = 'frozen', updated_at = now() WHERE id = %s", (card_id,))
        write_audit(conn, user, "card.frozen", "card", card_id, {"last4": card["last4"]}, via_agent)
    return {"id": card_id, "last4": card["last4"], "status": "frozen"}


def unfreeze_card(conn: psycopg.Connection, user: CurrentUser, card_id: UUID) -> dict:
    if user.role != "employee":
        raise Forbidden("Only an employee can unfreeze a card.")
    with conn.transaction():
        card = get_card_for(conn, user, card_id, lock=True)
        conn.execute("UPDATE cards SET status = 'active', updated_at = now() WHERE id = %s", (card_id,))
        write_audit(conn, user, "card.unfrozen", "card", card_id, {"last4": card["last4"]})
    return {"id": card_id, "last4": card["last4"], "status": "active"}


def request_unfreeze(conn: psycopg.Connection, user: CurrentUser, card_id: UUID, via_agent: bool = False) -> dict:
    """A customer asks for a card to be unfrozen. Nothing changes until an employee approves."""
    if user.role != "customer":
        raise Forbidden("Only the card's owner can request an unfreeze.")
    if user.limited:
        raise Forbidden("You verified with a PIN. Log in with your password to do this.")
    with conn.transaction():
        card = get_card_for(conn, user, card_id, lock=True)
        if card["status"] != "frozen":
            raise InvalidRequest("That card is not frozen.")
        waiting = conn.execute(
            "SELECT id FROM pending_approvals WHERE status = 'pending' AND action = 'card.unfreeze' "
            "AND payload->>'card_id' = %s",
            (str(card_id),),
        ).fetchone()
        if waiting:
            return {"id": waiting["id"], "status": "pending", "last4": card["last4"], "already_requested": True}
        approval = conn.execute(
            "INSERT INTO pending_approvals (requested_for, action, payload) VALUES (%s, 'card.unfreeze', %s) RETURNING id",
            (user.id, Jsonb({"card_id": str(card_id), "last4": card["last4"], "account_number": card["account_number"]})),
        ).fetchone()
        write_audit(conn, user, "card.unfreeze_requested", "card", card_id, {"approval_id": str(approval["id"])}, via_agent)
    return {"id": approval["id"], "status": "pending", "last4": card["last4"], "already_requested": False}


def list_approvals(conn: psycopg.Connection, user: CurrentUser, status: str = "pending") -> list[dict]:
    if user.role != "employee":
        raise Forbidden("Only employees can see approval requests.")
    if status not in ("pending", "approved", "rejected"):
        raise InvalidRequest("Status must be pending, approved or rejected.")
    return conn.execute(
        """
        SELECT p.id, p.action, p.payload, p.status, p.created_at, u.full_name AS requested_for_name,
               (SELECT bool_or(al.via_agent) FROM audit_log al
                 WHERE al.action = 'card.unfreeze_requested' AND al.detail->>'approval_id' = p.id::text) AS via_agent
        FROM pending_approvals p JOIN users u ON u.id = p.requested_for
        WHERE p.status = %s ORDER BY p.created_at LIMIT 100
        """,
        (status,),
    ).fetchall()


def decide_approval(conn: psycopg.Connection, user: CurrentUser, approval_id: UUID, decision: str) -> dict:
    if user.role != "employee":
        raise Forbidden("Only employees can decide approval requests.")
    if decision not in ("approve", "reject"):
        raise InvalidRequest("Decision must be approve or reject.")
    with conn.transaction():
        approval = conn.execute(
            "SELECT id, action, payload, status FROM pending_approvals WHERE id = %s FOR UPDATE", (approval_id,)
        ).fetchone()
        if approval is None:
            raise NotFound("Approval request not found.")
        if approval["status"] != "pending":
            raise Conflict(f"This request was already {approval['status']}.")
        new_status = "approved" if decision == "approve" else "rejected"
        if decision == "approve" and approval["action"] == "card.unfreeze":
            # The employee approves exactly what the stored payload says, nothing else.
            unfreeze_card(conn, user, UUID(approval["payload"]["card_id"]))
        conn.execute(
            "UPDATE pending_approvals SET status = %s, decided_by = %s, decided_at = now() WHERE id = %s",
            (new_status, user.id, approval_id),
        )
        write_audit(conn, user, f"approval.{new_status}", "approval", approval_id, {"action": approval["action"]})
    return {"id": approval_id, "status": new_status}
