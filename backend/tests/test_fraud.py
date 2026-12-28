"""Fraud scoring rules and the employee review queue."""
import pytest

from app.errors import Conflict, Forbidden, InsufficientFunds
from app.services.fraud import HOLD_THRESHOLD, FraudResult, TransferFeatures, score_transfer
from app.services.fraud_review import decide_alert, list_alerts
from app.services.transfers import create_transfer

RISKY = lambda features: FraudResult(score=0.9, reasons=["Test reason"])
SAFE = lambda features: FraudResult(score=0.0)


@pytest.fixture
def held(conn, bank):
    """Alice ($100.00) has a $90.00 transfer to Bob held. Returns everything a test needs."""
    alice, bob, employee = bank.user(), bank.user(), bank.user("employee")
    a, b = bank.account(alice, 10_000), bank.account(bob, 0)
    create_transfer(conn, alice, a["id"], b["account_number"], 9_000, "held-key-0001", scorer=RISKY)
    alert = list_alerts(conn, employee)[0]
    return alice, a, b, employee, alert


def test_small_ordinary_transfer_is_not_held():
    result = score_transfer(TransferFeatures(amount_cents=2_500, sender_balance_cents=500_000, receiver_balance_cents=80_000))
    assert result.score < HOLD_THRESHOLD and result.reasons == []


def test_draining_an_account_is_held_with_reasons():
    result = score_transfer(TransferFeatures(amount_cents=495_000, sender_balance_cents=500_000, receiver_balance_cents=80_000))
    assert result.score >= HOLD_THRESHOLD
    assert 1 <= len(result.reasons) <= 3


def test_queue_shows_the_held_transfer(held):
    alice, a, b, _, alert = held
    assert alert["amount_cents"] == 9_000
    assert alert["from_account_number"] == a["account_number"]
    assert alert["reasons"] == ["Test reason"]


def test_approve_moves_the_money(conn, bank, held):
    _, a, b, employee, alert = held
    result = decide_alert(conn, employee, alert["id"], "approve")

    assert result["transaction_status"] == "completed"
    assert bank.balance(a) == 1_000 and bank.balance(b) == 9_000
    assert list_alerts(conn, employee) == []
    actions = [row["action"] for row in conn.execute("SELECT action FROM audit_log ORDER BY created_at")]
    assert actions == ["transfer.held", "fraud_alert.approved"]


def test_reject_moves_nothing(conn, bank, held):
    _, a, b, employee, alert = held
    result = decide_alert(conn, employee, alert["id"], "reject")

    assert result["transaction_status"] == "rejected"
    assert bank.balance(a) == 10_000 and bank.balance(b) == 0


def test_an_alert_can_only_be_decided_once(conn, bank, held):
    _, a, _, employee, alert = held
    decide_alert(conn, employee, alert["id"], "approve")
    with pytest.raises(Conflict):
        decide_alert(conn, employee, alert["id"], "approve")
    assert bank.balance(a) == 1_000  # not paid twice


def test_approval_rechecks_the_balance(conn, bank, held):
    alice, a, b, employee, alert = held
    # While the transfer waited, Alice spent most of her money elsewhere.
    create_transfer(conn, alice, a["id"], b["account_number"], 5_000, "later-key-0001", scorer=SAFE)
    with pytest.raises(InsufficientFunds):
        decide_alert(conn, employee, alert["id"], "approve")
    assert bank.balance(a) == 5_000
    assert list_alerts(conn, employee)[0]["status"] == "open"  # still waiting, can be rejected


def test_customers_cannot_see_or_decide_alerts(conn, held):
    alice, _, _, _, alert = held
    with pytest.raises(Forbidden):
        list_alerts(conn, alice)
    with pytest.raises(Forbidden):
        decide_alert(conn, alice, alert["id"], "approve")


def test_review_through_the_api(client, bank, held):
    _, _, _, employee, alert = held
    listed = client.get("/fraud/alerts", headers=bank.headers(employee))
    assert listed.status_code == 200 and len(listed.json()) == 1
    decided = client.post(f"/fraud/alerts/{alert['id']}/decision", json={"decision": "reject"}, headers=bank.headers(employee))
    assert decided.status_code == 200 and decided.json()["status"] == "rejected"
    again = client.post(f"/fraud/alerts/{alert['id']}/decision", json={"decision": "reject"}, headers=bank.headers(employee))
    assert again.status_code == 409


def test_many_transfers_in_an_hour_raise_the_score():
    calm = score_transfer(TransferFeatures(amount_cents=40_000, sender_balance_cents=500_000, receiver_balance_cents=80_000))
    busy = score_transfer(TransferFeatures(amount_cents=40_000, sender_balance_cents=500_000, receiver_balance_cents=80_000, transfers_last_hour=4))
    assert busy.score > calm.score and any("last hour" in reason for reason in busy.reasons)


def test_an_amount_far_above_the_customers_usual_is_flagged():
    result = score_transfer(TransferFeatures(amount_cents=240_000, sender_balance_cents=900_000, receiver_balance_cents=80_000,
                                             typical_amount_cents=4_000, new_payee=True))
    assert result.score >= HOLD_THRESHOLD
    assert any("usual" in reason for reason in result.reasons) and "First transfer to this account" in result.reasons


def test_a_small_payment_to_a_new_payee_is_not_held():
    result = score_transfer(TransferFeatures(amount_cents=2_000, sender_balance_cents=500_000, receiver_balance_cents=80_000, new_payee=True))
    assert result.score < HOLD_THRESHOLD and result.reasons == []
