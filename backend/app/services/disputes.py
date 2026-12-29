"""Disputes: a customer questions a transfer they sent."""
from uuid import UUID

import psycopg

from app.errors import Conflict, Forbidden, InvalidRequest, NotFound
from app.security import CurrentUser
from app.services.audit import write_audit

_OWN_TRANSACTION_SQL = """
    SELECT t.id, t.amount_cents, t.status
    FROM transactions t JOIN accounts a ON a.id = t.from_account_id
    WHERE a.user_id = %s
"""


def find_own_transaction_by_reference(conn: psycopg.Connection, user: CurrentUser, reference: str) -> dict:
    """References look like TR-3F9A1C2B: the first eight characters of the transaction's ID."""
    prefix = reference.strip().upper().removeprefix("TR-").lower()
    if len(prefix) != 8 or any(ch not in "0123456789abcdef" for ch in prefix):
        raise InvalidRequest("A reference looks like TR-3F9A1C2B.")
    rows = conn.execute(
        _OWN_TRANSACTION_SQL + " AND replace(t.id::text, '-', '') LIKE %s", (user.id, prefix + "%")
    ).fetchall()
    if len(rows) != 1:
        raise NotFound("You have not sent a transfer with that reference.")
    return rows[0]


def open_dispute(conn: psycopg.Connection, user: CurrentUser, transaction_id: UUID, reason: str, via_agent: bool = False) -> dict:
    if user.role != "customer":
        raise Forbidden("Only customers can open a dispute.")
    if user.limited:
        raise Forbidden("You verified with a PIN. Log in with your password to do this.")
    reason = reason.strip()
    if not 5 <= len(reason) <= 500:
        raise InvalidRequest("Give a reason between 5 and 500 characters.")
    with conn.transaction():
        # Ownership in the query: only a transfer sent from the caller's own account is found.
        txn = conn.execute(_OWN_TRANSACTION_SQL + " AND t.id = %s FOR UPDATE OF t", (user.id, transaction_id)).fetchone()
        if txn is None:
            raise NotFound("Transaction not found.")
        if conn.execute("SELECT 1 FROM disputes WHERE transaction_id = %s AND status = 'open'", (transaction_id,)).fetchone():
            raise Conflict("This transfer already has an open dispute.")
        dispute = conn.execute(
            "INSERT INTO disputes (transaction_id, opened_by, reason) VALUES (%s, %s, %s) RETURNING id, status, created_at",
            (transaction_id, user.id, reason),
        ).fetchone()
        write_audit(conn, user, "dispute.opened", "transaction", transaction_id, {"dispute_id": str(dispute["id"])}, via_agent)
    return {**dispute, "transaction_id": transaction_id}
