"""The trainable fraud model: who may train it, that it learns, and that switching it on changes live scoring."""
import random

import pytest
from psycopg.types.json import Jsonb

from app.errors import Forbidden, InvalidRequest
from app.services import fraud_model
from app.services.fraud import TransferFeatures, score_transfer
from app.services.transfers import create_transfer


@pytest.fixture
def history(conn, bank):
    """600 labelled transfers: fraud drains accounts to new payees, genuine ones are small and familiar."""
    alice, bob = bank.user(), bank.user()
    a, b = bank.account(alice, 5_000_000), bank.account(bob, 100)
    # Spread over four senders: training uses at most 200 unreviewed transfers per sending account.
    senders = [a["id"]] + [bank.account(bank.user(), 5_000_000)["id"] for _ in range(3)]
    rng = random.Random(7)
    rows = []
    for n in range(600):
        fraud = n % 10 == 0
        features = TransferFeatures(
            amount_cents=rng.randint(200_000, 480_000) if fraud else rng.randint(500, 30_000), sender_balance_cents=500_000,
            receiver_balance_cents=80_000, new_payee=fraud or rng.random() < 0.1,
            transfers_last_hour=rng.randint(1, 5) if fraud else 0, typical_amount_cents=8_000)
        # Between three and four days old: recent enough to count for drift, too old for today's limit.
        rows.append((senders[n % 4], b["id"], features.amount_cents, "rejected" if fraud else "completed", f"history-{n:04d}",
                     Jsonb(fraud_model.as_json(features)), fraud or None, 5_000 - n))
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO transactions (from_account_id, to_account_id, amount_cents, status, idempotency_key, features, fraud_label, created_at) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, now() - make_interval(mins => %s))", rows)
    return {"alice": alice, "a": a, "b": b, "admin": bank.user("admin")}


def test_only_an_admin_can_train_or_switch(conn, history):
    with pytest.raises(Forbidden):
        fraud_model.train(conn, history["alice"])
    with pytest.raises(Forbidden):
        fraud_model.choose(conn, history["alice"], None)


def test_training_needs_enough_reviewed_history(conn, bank):
    with pytest.raises(InvalidRequest, match="Not enough"):
        fraud_model.train(conn, bank.user("admin"))


def test_a_trained_model_separates_fraud_on_transfers_it_never_saw(conn, history):
    result = fraud_model.train(conn, history["admin"])
    metrics = result["metrics"]
    assert metrics["test_rows"] == 120 and metrics["model"]["recall"] >= 0.9 and metrics["model"]["precision"] >= 0.9
    assert fraud_model.overview(conn, history["admin"])["active_version"] is None  # training never switches itself on


def test_switching_the_model_on_changes_live_scoring_and_back(conn, bank, history):
    version = fraud_model.train(conn, history["admin"])["version"]
    assert fraud_model.active_scorer(conn) is score_transfer
    fraud_model.choose(conn, history["admin"], version)
    scorer = fraud_model.active_scorer(conn)
    risky = scorer(TransferFeatures(450_000, 500_000, 80_000, new_payee=True, transfers_last_hour=4, typical_amount_cents=8_000))
    calm = scorer(TransferFeatures(2_000, 500_000, 80_000, typical_amount_cents=8_000))
    assert risky.score >= 0.5 > calm.score and risky.reasons

    # A live transfer now records the facts it was scored on, ready for the next training run.
    sent = create_transfer(conn, history["alice"], history["a"]["id"], history["b"]["account_number"], 1_500, "model-live-0001")
    assert sent["status"] == "completed"
    assert conn.execute("SELECT features FROM transactions WHERE id = %s", (sent["id"],)).fetchone()["features"]["amount_cents"] == 1_500

    fraud_model.choose(conn, history["admin"], None)
    assert fraud_model.active_scorer(conn) is score_transfer


def test_drift_is_reported_when_recent_transfers_change_shape(conn, history):
    version = fraud_model.train(conn, history["admin"])["version"]
    fraud_model.choose(conn, history["admin"], version)
    calm = fraud_model.overview(conn, history["admin"])
    assert all(row["status"] in ("stable", "watch") for row in calm["drift"])
    # Everyone suddenly sends huge amounts to new payees.
    conn.execute("UPDATE transactions SET features = features || '{\"amount_cents\": 450000, \"new_payee\": true}'::jsonb")
    shifted = {row["input"]: row["status"] for row in fraud_model.overview(conn, history["admin"])["drift"]}
    assert shifted["Size of the amount"] == "drifted" and shifted["First payment to this person"] == "drifted"


def test_one_customer_cannot_flood_the_training_data(conn, bank, history):
    # 1,000 tiny unreviewed transfers from one account: only the newest 200 of them are used.
    flooder = bank.account(bank.user(), 5_000_000)
    features = Jsonb(fraud_model.as_json(TransferFeatures(amount_cents=100, sender_balance_cents=500_000, receiver_balance_cents=100,
                                                           new_payee=False, transfers_last_hour=40, typical_amount_cents=100)))
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO transactions (from_account_id, to_account_id, amount_cents, status, idempotency_key, features, created_at) "
            "VALUES (%s, %s, 100, 'completed', %s, %s, now() - make_interval(mins => %s))",
            [(flooder["id"], history["b"]["id"], f"flood-{n:04d}", features, 6_000 + n) for n in range(1_000)])
    assert len(fraud_model._labelled(conn)) == 600 + 200
