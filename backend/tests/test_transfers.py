"""Transfers: the five cases PLAN.md requires, plus the rules around them."""
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

from app.db import connect
from app.errors import Conflict, Forbidden, InsufficientFunds, InvalidRequest, NotFound
from app.services.fraud import FraudResult
from app.services.transfers import create_transfer


SAFE = lambda features: FraudResult(score=0.0)  # these tests are about money, not scoring


def send(conn, user, sender, receiver, amount, key="key-00000001", **kwargs):
    kwargs.setdefault("scorer", SAFE)
    return create_transfer(
        conn,
        user,
        from_account_id=sender["id"],
        to_account_number=receiver["account_number"],
        amount_cents=amount,
        idempotency_key=key,
        **kwargs,
    )


@pytest.fixture
def pair(bank):
    """Two customers: alice with $100.00, bob with $20.00."""
    alice, bob = bank.user(), bank.user()
    return alice, bank.account(alice, 10_000), bob, bank.account(bob, 2_000)


def test_success_moves_money_and_writes_audit(conn, bank, pair):
    alice, a, _, b = pair
    result = send(conn, alice, a, b, 2_500)

    assert result["status"] == "completed"
    assert bank.balance(a) == 7_500
    assert bank.balance(b) == 4_500
    audit = conn.execute("SELECT action, actor_id, via_agent FROM audit_log").fetchall()
    assert audit == [{"action": "transfer.completed", "actor_id": alice.id, "via_agent": False}]


def test_insufficient_funds_changes_nothing(conn, bank, pair):
    alice, a, _, b = pair
    with pytest.raises(InsufficientFunds):
        send(conn, alice, a, b, 10_001)

    assert bank.balance(a) == 10_000
    assert bank.balance(b) == 2_000
    assert bank.count("transactions") == 0
    assert bank.count("audit_log") == 0


def test_repeated_request_key_moves_money_once(conn, bank, pair):
    alice, a, _, b = pair
    first = send(conn, alice, a, b, 2_500, key="same-key-1")
    second = send(conn, alice, a, b, 2_500, key="same-key-1")

    assert second["id"] == first["id"]
    assert second["replayed"] is True
    assert bank.balance(a) == 7_500
    assert bank.count("transactions") == 1


def test_request_key_reused_for_a_different_transfer_is_refused(conn, bank, pair):
    alice, a, _, b = pair
    send(conn, alice, a, b, 2_500, key="same-key-1")
    with pytest.raises(Conflict):
        send(conn, alice, a, b, 9_999, key="same-key-1")
    assert bank.balance(a) == 7_500


def test_same_key_sent_twice_at_once_moves_money_once(conn, bank, pair):
    alice, a, _, b = pair

    def attempt(_):
        with connect() as own_connection:
            return send(own_connection, alice, a, b, 2_500, key="race-key-1")

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(attempt, range(2)))

    assert results[0]["id"] == results[1]["id"]
    assert bank.balance(a) == 7_500
    assert bank.count("transactions") == 1


def test_high_fraud_score_holds_the_transfer(conn, bank, pair):
    alice, a, _, b = pair
    risky = lambda features: FraudResult(score=0.93, reasons=["Amount is most of the balance"])
    result = send(conn, alice, a, b, 9_000, scorer=risky)

    assert result["status"] == "held"
    assert bank.balance(a) == 10_000  # no money moved
    assert bank.balance(b) == 2_000
    alert = conn.execute("SELECT score, reasons, status FROM fraud_alerts").fetchone()
    assert alert == {"score": 0.93, "reasons": ["Amount is most of the balance"], "status": "open"}
    assert conn.execute("SELECT action FROM audit_log").fetchone()["action"] == "transfer.held"


def test_customer_cannot_send_from_someone_elses_account(conn, bank, pair):
    alice, a, bob, b = pair
    with pytest.raises(NotFound):  # "not found", not "forbidden": the ID's existence is not confirmed
        send(conn, bob, a, b, 100)
    assert bank.balance(a) == 10_000
    assert bank.count("transactions") == 0


def test_employee_cannot_send_money(conn, bank, pair):
    _, a, _, b = pair
    with pytest.raises(Forbidden):
        send(conn, bank.user("employee"), a, b, 100)


@pytest.mark.parametrize("amount", [0, -500])
def test_amount_must_be_positive(conn, pair, amount):
    alice, a, _, b = pair
    with pytest.raises(InvalidRequest):
        send(conn, alice, a, b, amount)


def test_cannot_send_to_the_same_account(conn, pair):
    alice, a, _, _ = pair
    with pytest.raises(InvalidRequest):
        send(conn, alice, a, a, 100)


def test_frozen_account_cannot_send(conn, bank, pair):
    alice, _, _, b = pair
    frozen = bank.account(alice, 5_000, status="frozen")
    with pytest.raises(InvalidRequest):
        send(conn, alice, frozen, b, 100)


def test_two_transfers_at_once_cannot_overspend(conn, bank, pair):
    """Both want $60.00 from a $100.00 balance. The row lock lets only one win."""
    alice, a, _, b = pair

    def attempt(n):
        with connect() as own_connection:
            try:
                return send(own_connection, alice, a, b, 6_000, key=f"overspend-{n}")["status"]
            except InsufficientFunds:
                return "insufficient"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = sorted(pool.map(attempt, range(2)))

    assert outcomes == ["completed", "insufficient"]
    assert bank.balance(a) == 4_000


def test_database_refuses_bad_rows_even_if_the_code_is_wrong(conn, bank, pair):
    _, a, _, b = pair
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE accounts SET balance_cents = -1 WHERE id = %s", (a["id"],))
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(
            "INSERT INTO transactions (from_account_id, to_account_id, amount_cents, status, idempotency_key) "
            "VALUES (%s, %s, 100, 'completed', 'self-transfer')",
            (a["id"], a["id"]),
        )
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("UPDATE accounts SET status = 'closed' WHERE id = %s", (b["id"],))


def test_audit_log_cannot_be_changed_or_deleted(conn, pair):
    alice, a, _, b = pair
    send(conn, alice, a, b, 100)
    with pytest.raises(psycopg.errors.RaiseException):
        conn.execute("UPDATE audit_log SET action = 'edited'")
    with pytest.raises(psycopg.errors.RaiseException):
        conn.execute("DELETE FROM audit_log")


def test_a_malformed_account_number_is_rejected(conn, pair):
    alice, a, _, _ = pair
    with pytest.raises(InvalidRequest, match="not a PuffinBank account number"):
        send(conn, alice, a, {"account_number": "12345"}, 100)


def test_a_frozen_account_cannot_receive(conn, bank, pair):
    alice, a, bob, _ = pair
    frozen = bank.account(bob, 0, status="frozen")
    with pytest.raises(InvalidRequest, match="cannot receive"):
        send(conn, alice, a, frozen, 100)
    assert bank.balance(a) == 10_000


def test_the_daily_limit_counts_held_transfers_too(conn, bank):
    alice, bob = bank.user(), bank.user()
    a, b = bank.account(alice, 2_000_000), bank.account(bob, 100)
    send(conn, alice, a, b, 600_000, key="limit-key-01", scorer=lambda features: FraudResult(score=0.9, reasons=["Test"]))
    with pytest.raises(InvalidRequest, match="daily limit"):
        send(conn, alice, a, b, 500_000, key="limit-key-02")
    send(conn, alice, a, b, 400_000, key="limit-key-03")  # exactly up to the limit is allowed
    assert bank.balance(a) == 1_600_000  # only the completed one moved money
