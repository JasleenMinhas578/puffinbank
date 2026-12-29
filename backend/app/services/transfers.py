"""Sending money. The one place where balances change.

The steps follow PLAN.md "Transfer logic". Two ideas do most of the work:

- A database transaction makes the debit, the credit, the transaction row and
  the audit row one unit: all of them are saved, or none are.
- Row locks (`SELECT ... FOR UPDATE`) make two transfers touching the same
  account wait for each other, so neither can spend money the other already
  spent. Locking in a fixed order (lowest ID first) stops two transfers from
  each holding one lock and waiting forever for the other (a deadlock).
"""
from collections.abc import Callable
import re
from uuid import UUID

import psycopg
from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb

from app.errors import Conflict, Forbidden, InsufficientFunds, InvalidRequest, NotFound
from app.security import CurrentUser
from app.services.audit import write_audit
from app.services.fraud import HOLD_THRESHOLD, FraudResult, TransferFeatures, score_transfer
from app.services.fraud_model import active_scorer, as_json

Scorer = Callable[[TransferFeatures], FraudResult]

_RESULT_SQL = """
    SELECT t.id, t.status, t.amount_cents, t.from_account_id, t.created_at,
           receiver.account_number AS to_account_number
    FROM transactions t
    JOIN accounts sender ON sender.id = t.from_account_id
    JOIN accounts receiver ON receiver.id = t.to_account_id
    WHERE t.idempotency_key = %s AND sender.user_id = %s
"""


def _find_by_key(conn: psycopg.Connection, user: CurrentUser, key: str) -> dict | None:
    return conn.execute(_RESULT_SQL, (key, user.id)).fetchone()


def _replay(original: dict, from_account_id: UUID, to_account_number: str, amount_cents: int) -> dict:
    """A request key was reused. Return the first result, if it is the same request."""
    same_request = (
        original["from_account_id"] == from_account_id
        and original["to_account_number"] == to_account_number
        and original["amount_cents"] == amount_cents
    )
    if not same_request:
        raise Conflict("This request key was already used for a different transfer.")
    return {**original, "replayed": True}


ACCOUNT_NUMBER = re.compile(r"PB[A-Z0-9]{8}")
DAILY_LIMIT_CENTS = 1_000_000  # $10,000.00, as the transfer-limits policy says


def create_transfer(
    conn: psycopg.Connection,
    user: CurrentUser,
    from_account_id: UUID,
    to_account_number: str,
    amount_cents: int,
    idempotency_key: str,
    scorer: Scorer | None = None,
    via_agent: bool = False,
    description: str = "",
) -> dict:
    description = " ".join(description.split())[:80]
    # 1. Validate. Role check, then ownership check inside the query.
    if user.role != "customer":
        raise Forbidden("Only customers can send money.")
    if user.limited:
        raise Forbidden("You verified with a PIN, which lets you look and freeze a card. Log in with your password to move money.")
    if amount_cents <= 0:
        raise InvalidRequest("The amount must be more than $0.00.")
    to_account_number = to_account_number.strip().upper()
    if not ACCOUNT_NUMBER.fullmatch(to_account_number):
        raise InvalidRequest("That is not a PuffinBank account number. They are PB followed by 8 characters, for example PB10000233.")

    sender = conn.execute(
        "SELECT id, account_number FROM accounts WHERE id = %s AND user_id = %s",
        (from_account_id, user.id),
    ).fetchone()
    if sender is None:
        raise NotFound("Account not found.")

    # 2. A repeated request key returns the original result and moves nothing.
    original = _find_by_key(conn, user, idempotency_key)
    if original is not None:
        return _replay(original, from_account_id, to_account_number, amount_cents)

    receiver = conn.execute(
        "SELECT id FROM accounts WHERE account_number = %s", (to_account_number,)
    ).fetchone()
    if receiver is None:
        raise InvalidRequest("No account has that number.")
    if receiver["id"] == sender["id"]:
        raise InvalidRequest("The sending and receiving accounts must be different.")

    try:
        # 3. One database transaction. Leaving the block normally commits;
        #    any exception inside it rolls everything back.
        with conn.transaction():
            locked = conn.execute(
                """
                SELECT id, balance_cents, status FROM accounts
                WHERE id = ANY(%s)
                ORDER BY id
                FOR UPDATE
                """,
                ([sender["id"], receiver["id"]],),
            ).fetchall()
            by_id = {row["id"]: row for row in locked}
            sender_row, receiver_row = by_id[sender["id"]], by_id[receiver["id"]]

            if sender_row["status"] != "active":
                raise InvalidRequest("This account is frozen and cannot send money.")
            if receiver_row["status"] != "active":
                raise InvalidRequest("That account cannot receive money right now.")

            # The daily limit from the transfer-limits policy, counted per account since 00:00 UTC.
            # Held transfers count too, or holding would be a way around the limit.
            history = conn.execute(
                """
                SELECT coalesce(sum(amount_cents) FILTER (WHERE created_at >= date_trunc('day', now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'
                                                          AND status IN ('completed', 'held')), 0) AS sent_today,
                       count(*) FILTER (WHERE created_at > now() - interval '1 hour' AND status <> 'rejected') AS last_hour,
                       coalesce(avg(amount_cents) FILTER (WHERE status = 'completed'), 0)::bigint AS typical,
                       count(*) FILTER (WHERE to_account_id = %s AND status = 'completed') AS to_this_payee
                FROM transactions WHERE from_account_id = %s
                """,
                (receiver["id"], sender["id"]),
            ).fetchone()
            if history["sent_today"] + amount_cents > DAILY_LIMIT_CENTS:
                left = max(DAILY_LIMIT_CENTS - history["sent_today"], 0)
                raise InvalidRequest(f"This is over the daily limit of $10,000.00 for this account. You can still send ${left / 100:,.2f} today.")

            # 4. Balance check, made while holding the lock so it cannot go stale.
            if sender_row["balance_cents"] < amount_cents:
                raise InsufficientFunds("The balance does not cover this amount.")

            # 5. Score before any money moves.
            # The live scorer is the model the admin switched on, or the rules if there is none.
            features = TransferFeatures(
                amount_cents=amount_cents,
                sender_balance_cents=sender_row["balance_cents"],
                receiver_balance_cents=receiver_row["balance_cents"],
                new_payee=history["to_this_payee"] == 0,
                transfers_last_hour=history["last_hour"],
                typical_amount_cents=history["typical"],
            )
            try:
                result = (scorer or active_scorer(conn))(features)
            except (KeyError, IndexError, TypeError, ValueError, ZeroDivisionError):
                # A damaged model must never stop the bank. Fall back to the fixed rules.
                result = score_transfer(features)
            held = result.score >= HOLD_THRESHOLD
            status = "held" if held else "completed"

            txn = conn.execute(
                """
                INSERT INTO transactions
                    (from_account_id, to_account_id, amount_cents, status, fraud_score, idempotency_key, description, features)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id, status, amount_cents, from_account_id, created_at
                """,
                (sender["id"], receiver["id"], amount_cents, status, result.score, idempotency_key, description, Jsonb(as_json(features))),
            ).fetchone()

            if held:
                # 6. Held: record why, move no money.
                conn.execute(
                    "INSERT INTO fraud_alerts (transaction_id, score, reasons) VALUES (%s, %s, %s)",
                    (txn["id"], result.score, Jsonb(result.reasons)),
                )
            else:
                # 7. Completed: debit and credit.
                _move_money(conn, sender["id"], receiver["id"], amount_cents)

            # 8. Audit record, in the same transaction.
            write_audit(
                conn,
                user,
                action="transfer.held" if held else "transfer.completed",
                target_type="transaction",
                target_id=txn["id"],
                detail={
                    "amount_cents": amount_cents,
                    "from_account": sender["account_number"],
                    "to_account": to_account_number,
                },
                via_agent=via_agent,
            )
    except UniqueViolation:
        # Two requests with the same key arrived at the same moment. The
        # unique index let exactly one through; this one returns its result.
        original = _find_by_key(conn, user, idempotency_key)
        if original is None:
            raise Conflict("This request key is already in use.")
        return _replay(original, from_account_id, to_account_number, amount_cents)

    return {**txn, "to_account_number": to_account_number, "replayed": False}


def _move_money(conn: psycopg.Connection, sender_id: UUID, receiver_id: UUID, amount_cents: int) -> None:
    """Debit and credit. The caller must already hold both row locks."""
    conn.execute(
        "UPDATE accounts SET balance_cents = balance_cents - %s, updated_at = now() WHERE id = %s",
        (amount_cents, sender_id),
    )
    conn.execute(
        "UPDATE accounts SET balance_cents = balance_cents + %s, updated_at = now() WHERE id = %s",
        (amount_cents, receiver_id),
    )
