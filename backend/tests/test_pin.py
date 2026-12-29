"""PIN verification from the public support chat: a weak secret buys a small session."""
import pytest

from app.errors import Forbidden, NotAuthenticated
from app.security import hash_password, read_token
from app.services import auth, chat, investing
from app.services.transfers import create_transfer


@pytest.fixture
def ava(conn, bank):
    user = bank.user()
    conn.execute("UPDATE users SET pin_hash = %s WHERE id = %s", (hash_password("2468"), user.id))
    email = conn.execute("SELECT email FROM users WHERE id = %s", (user.id,)).fetchone()["email"]
    return {"user": user, "email": email}


def test_the_right_pin_gives_a_limited_session(conn, ava):
    result = auth.verify_pin(conn, ava["email"], "2468")
    user = read_token(result["access_token"])
    assert user.id == ava["user"].id and user.limited is True


def test_a_pin_session_can_look_but_cannot_move_money(conn, bank, ava):
    account = bank.account(ava["user"], 50_000)
    other = bank.account(bank.user(), 0)
    limited = read_token(auth.verify_pin(conn, ava["email"], "2468")["access_token"])
    with pytest.raises(Forbidden, match="password"):
        create_transfer(conn, limited, account["id"], other["account_number"], 1_000, "pin-move-0001")
    with pytest.raises(Forbidden, match="password"):
        investing.place_order(conn, limited, account["id"], account["id"], "buy", 1_000, "pin-order-0001")
    assert conn.execute("SELECT balance_cents FROM accounts WHERE id = %s", (account["id"],)).fetchone()["balance_cents"] == 50_000


def test_three_wrong_pins_lock_pin_verification(conn, ava):
    for _ in range(3):
        with pytest.raises(NotAuthenticated, match="do not match"):
            auth.verify_pin(conn, ava["email"], "0000")
    with pytest.raises(NotAuthenticated, match="locked"):
        auth.verify_pin(conn, ava["email"], "2468")  # even the right PIN waits


def test_staff_and_people_without_a_pin_cannot_use_one(conn, bank):
    employee = bank.user("employee")
    conn.execute("UPDATE users SET pin_hash = %s WHERE id = %s", (hash_password("2468"), employee.id))
    email = conn.execute("SELECT email FROM users WHERE id = %s", (employee.id,)).fetchone()["email"]
    with pytest.raises(NotAuthenticated):
        auth.verify_pin(conn, email, "2468")
    customer = bank.user()
    email = conn.execute("SELECT email FROM users WHERE id = %s", (customer.id,)).fetchone()["email"]
    with pytest.raises(NotAuthenticated):
        auth.verify_pin(conn, email, "2468")


@pytest.mark.parametrize("question", ["What is my balance?", "show me my transactions", "Freeze my card", "send $500 to PB10000001", "I want to open a dispute"])
def test_the_public_chat_asks_who_you_are_before_anything_on_an_account(conn, question):
    result = chat.answer_public(conn, question)  # no model is called for these
    assert result["needs_identity"] is True and "Log in" in result["answer"]
    assert conn.execute("SELECT count(*) AS n FROM llm_calls").fetchone()["n"] == 0


@pytest.mark.parametrize("question", ["What does a replacement card cost?", "Why would my payment be put on hold?", "How long do I have to dispute a transfer?"])
def test_general_questions_are_not_mistaken_for_account_requests(question):
    assert chat._ACCOUNT_REQUEST.search(question) is None


def test_a_pin_session_cannot_ask_to_unfreeze_or_open_a_dispute(conn, bank, ava):
    from uuid import uuid4
    from app.services import cards, disputes
    limited = read_token(auth.verify_pin(conn, ava["email"], "2468")["access_token"])
    with pytest.raises(Forbidden, match="password"):
        cards.request_unfreeze(conn, limited, uuid4())
    with pytest.raises(Forbidden, match="password"):
        disputes.open_dispute(conn, limited, uuid4(), "I did not make this transfer.")


def test_slow_pin_guessing_is_stopped_by_a_daily_limit(conn, ava):
    # Six failures spread over the day, none of them inside the same 15 minutes.
    conn.execute("ALTER TABLE audit_log DISABLE TRIGGER USER")
    try:
        for n in range(6):
            with pytest.raises(NotAuthenticated, match="do not match"):
                auth.verify_pin(conn, ava["email"], "0000")
            conn.execute("UPDATE audit_log SET created_at = created_at - interval '1 hour' WHERE action = 'login.failed'")
    finally:
        conn.execute("ALTER TABLE audit_log ENABLE TRIGGER USER")
    with pytest.raises(NotAuthenticated, match="locked"):
        auth.verify_pin(conn, ava["email"], "2468")


def test_a_damaged_model_cannot_stop_transfers(conn, bank):
    from psycopg.types.json import Jsonb
    alice, bob = bank.user(), bank.user()
    a, b = bank.account(alice, 100_000), bank.account(bob, 5_000)
    conn.execute("INSERT INTO fraud_models (version, rows_used, fraud_rows, weights, metrics, baseline, active) VALUES (99, 0, 0, %s, '{}', '{}', true)",
                 (Jsonb({"w": [1.0], "bias": 0}),))
    sent = create_transfer(conn, alice, a["id"], b["account_number"], 1_000, "damaged-model-0001")
    assert sent["status"] == "completed"
