"""Accounts and transaction history.

Every function does two checks:
1. Role check: is this role allowed to do this at all?
2. Ownership check: written into the SQL itself (`AND user_id = ...`), so a
   customer who guesses someone else's account ID simply finds nothing and
   gets "not found", the same answer as for an ID that does not exist.
"""
from uuid import UUID

import psycopg

from app.errors import Forbidden, NotFound
from app.security import CurrentUser


def list_accounts(conn: psycopg.Connection, user: CurrentUser) -> list[dict]:
    if user.role != "customer":
        raise Forbidden("Only customers have accounts to list.")
    return conn.execute(
        """
        SELECT a.id, a.account_number, a.account_type, a.balance_cents, a.status, a.created_at,
               COALESCE(
                   (SELECT json_agg(json_build_object('id', c.id, 'last4', c.last4, 'status', c.status,
                                -- Where the newest unfreeze request for this card stands, if there is one.
                                'unfreeze_request', (SELECT p.status FROM pending_approvals p
                                                     WHERE p.action = 'card.unfreeze' AND p.payload->>'card_id' = c.id::text
                                                     ORDER BY p.created_at DESC LIMIT 1))
                                    ORDER BY c.created_at)
                    FROM cards c WHERE c.account_id = a.id),
                   '[]'::json
               ) AS cards
        FROM accounts a
        WHERE a.user_id = %s
        ORDER BY a.account_type, a.account_number
        """,
        (user.id,),
    ).fetchall()


def get_account_for(conn: psycopg.Connection, user: CurrentUser, account_id: UUID) -> dict:
    """Return the account if this caller may see it, otherwise raise NotFound."""
    if user.role == "customer":
        row = conn.execute(
            "SELECT id, account_number, account_type, balance_cents, status FROM accounts WHERE id = %s AND user_id = %s",
            (account_id, user.id),
        ).fetchone()
    elif user.role == "employee":
        row = conn.execute(
            "SELECT id, account_number, account_type, balance_cents, status FROM accounts WHERE id = %s",
            (account_id,),
        ).fetchone()
    else:
        raise Forbidden("Your role cannot view account history.")
    if row is None:
        raise NotFound("Account not found.")
    return row


def list_transactions(
    conn: psycopg.Connection, user: CurrentUser, account_id: UUID, limit: int = 50
) -> dict:
    account = get_account_for(conn, user, account_id)
    limit = max(1, min(limit, 200))
    rows = conn.execute(
        """
        SELECT t.id, t.amount_cents, t.status, t.created_at, t.description,
               -- The other person's name, as a bank statement shows it.
               CASE WHEN t.from_account_id = %(id)s THEN receiver_owner.full_name
                    ELSE sender_owner.full_name END AS counterparty_name,
               CASE WHEN t.from_account_id = %(id)s THEN 'out' ELSE 'in' END AS direction,
               CASE WHEN t.from_account_id = %(id)s THEN receiver.account_number
                    ELSE sender.account_number END AS counterparty_account_number
        FROM transactions t
        JOIN accounts sender ON sender.id = t.from_account_id
        JOIN accounts receiver ON receiver.id = t.to_account_id
        JOIN users sender_owner ON sender_owner.id = sender.user_id
        JOIN users receiver_owner ON receiver_owner.id = receiver.user_id
        WHERE t.from_account_id = %(id)s
           -- Money in is shown only once it has actually arrived.
           OR (t.to_account_id = %(id)s AND t.status = 'completed')
        ORDER BY t.created_at DESC
        LIMIT %(limit)s
        """,
        {"id": account_id, "limit": limit},
    ).fetchall()
    return {"account": account, "transactions": rows}
