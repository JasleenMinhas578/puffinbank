"""The employee's fraud review queue: see held transfers, approve or reject."""
from uuid import UUID

import psycopg

from app.errors import Conflict, Forbidden, InsufficientFunds, InvalidRequest, NotFound
from app.security import CurrentUser
from app.services.audit import write_audit
from app.services.transfers import _move_money


def _require_employee(user: CurrentUser) -> None:
    if user.role != "employee":
        raise Forbidden("Only employees can review held transfers.")


def list_alerts(conn: psycopg.Connection, user: CurrentUser, status: str = "open") -> list[dict]:
    _require_employee(user)
    if status not in ("open", "approved", "rejected"):
        raise InvalidRequest("Status must be open, approved or rejected.")
    return conn.execute(
        """
        SELECT fa.id, fa.score, fa.reasons, fa.status, fa.created_at, fa.reviewed_at,
               t.id AS transaction_id, t.amount_cents,
               sender.account_number AS from_account_number,
               sender.balance_cents AS from_balance_cents,
               owner.full_name AS from_customer_name,
               receiver.account_number AS to_account_number,
               reviewer.full_name AS reviewed_by_name,
               t.description, payee.full_name AS to_customer_name,
               -- Context for the reviewer: what this customer normally sends, and whether they know the payee.
               (SELECT coalesce(avg(h.amount_cents), 0)::bigint FROM transactions h
                 WHERE h.from_account_id = t.from_account_id AND h.status = 'completed' AND h.id <> t.id) AS typical_amount_cents,
               (SELECT count(*) FROM transactions h
                 WHERE h.from_account_id = t.from_account_id AND h.to_account_id = t.to_account_id
                   AND h.status = 'completed' AND h.id <> t.id) AS sent_to_payee_before
        FROM fraud_alerts fa
        JOIN transactions t ON t.id = fa.transaction_id
        JOIN accounts sender ON sender.id = t.from_account_id
        JOIN users owner ON owner.id = sender.user_id
        JOIN accounts receiver ON receiver.id = t.to_account_id
        JOIN users payee ON payee.id = receiver.user_id
        LEFT JOIN users reviewer ON reviewer.id = fa.reviewed_by
        WHERE fa.status = %s
        ORDER BY CASE WHEN fa.status = 'open' THEN fa.created_at END, fa.reviewed_at DESC
        LIMIT 100
        """,
        (status,),
    ).fetchall()


def decide_alert(conn: psycopg.Connection, user: CurrentUser, alert_id: UUID, decision: str) -> dict:
    _require_employee(user)
    if decision not in ("approve", "reject"):
        raise InvalidRequest("Decision must be approve or reject.")

    with conn.transaction():
        # Lock the alert so two employees cannot decide the same one.
        alert = conn.execute(
            "SELECT id, status, transaction_id FROM fraud_alerts WHERE id = %s FOR UPDATE", (alert_id,)
        ).fetchone()
        if alert is None:
            raise NotFound("Alert not found.")
        if alert["status"] != "open":
            raise Conflict(f"This alert was already {alert['status']}.")

        txn = conn.execute(
            "SELECT id, from_account_id, to_account_id, amount_cents FROM transactions WHERE id = %s",
            (alert["transaction_id"],),
        ).fetchone()

        if decision == "approve":
            # The balance may have changed while the transfer waited, so the
            # locking, the balance check and the money movement all run again.
            locked = conn.execute(
                "SELECT id, balance_cents, status FROM accounts WHERE id = ANY(%s) ORDER BY id FOR UPDATE",
                ([txn["from_account_id"], txn["to_account_id"]],),
            ).fetchall()
            sender = next(row for row in locked if row["id"] == txn["from_account_id"])
            if sender["status"] != "active":
                raise InvalidRequest("The sending account is frozen, so this transfer cannot be approved. Reject it instead.")
            receiver = next(row for row in locked if row["id"] == txn["to_account_id"])
            if receiver["status"] != "active":
                raise InvalidRequest("The receiving account is frozen, so this transfer cannot be approved. Reject it instead.")
            if sender["balance_cents"] < txn["amount_cents"]:
                raise InsufficientFunds("The account no longer has enough money for this transfer. Reject it instead.")
            _move_money(conn, txn["from_account_id"], txn["to_account_id"], txn["amount_cents"])

        new_txn_status = "completed" if decision == "approve" else "rejected"
        new_alert_status = "approved" if decision == "approve" else "rejected"
        # The decision is also the label the fraud model learns from: rejected = fraud, approved = genuine.
        conn.execute("UPDATE transactions SET status = %s, fraud_label = %s, updated_at = now() WHERE id = %s",
                     (new_txn_status, decision == "reject", txn["id"]))
        conn.execute(
            "UPDATE fraud_alerts SET status = %s, reviewed_by = %s, reviewed_at = now() WHERE id = %s",
            (new_alert_status, user.id, alert_id),
        )
        write_audit(
            conn, user,
            action=f"fraud_alert.{new_alert_status}",
            target_type="transaction", target_id=txn["id"],
            detail={"alert_id": str(alert_id), "amount_cents": txn["amount_cents"]},
        )
    return {"id": alert_id, "status": new_alert_status, "transaction_id": txn["id"], "transaction_status": new_txn_status}
