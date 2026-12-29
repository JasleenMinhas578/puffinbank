"""Fixes that came out of the security review."""
import pytest

from app.errors import NotAuthenticated, TooManyRequests
from app.services import auth, llm
from app.services.agent import ungrounded_figures


def test_model_calls_are_budgeted_per_user(conn, bank):
    user, other = bank.user(), bank.user()
    with conn.cursor() as cur:
        cur.executemany("INSERT INTO llm_calls (user_id, provider, model, latency_ms) VALUES (%s, 'test', 'test', 1)",
                        [(user.id,)] * llm.CALLS_PER_MINUTE)
    with pytest.raises(TooManyRequests):
        llm.check_budget(conn, user.id)
    llm.check_budget(conn, other.id)  # one user's burst does not block another


def test_failed_logins_for_made_up_emails_cannot_flood_the_audit_log(conn, monkeypatch):
    monkeypatch.setattr(auth, "MAX_UNKNOWN_FAILURES", 3)
    for n in range(6):
        with pytest.raises(NotAuthenticated):
            auth.login(conn, f"nobody{n}@example.com", "guess")
    assert conn.execute("SELECT count(*) AS n FROM audit_log WHERE action = 'login.failed'").fetchone()["n"] == 3


def test_invented_figures_are_caught_however_they_are_written():
    sources = ["Balance: $1,234.56 in PB90000001"]
    assert not ungrounded_figures("You have $1234.56 in PB90000001.", sources)
    assert ungrounded_figures("You have 9,999 dollars.", sources)
    assert ungrounded_figures("You have USD 500.", sources)
    assert ungrounded_figures("It went to PB1A2B3C4D.", sources)


def test_secrets_typed_into_the_chat_never_reach_the_model():
    from app.services.agent import withhold_secrets
    text, removed = withhold_secrets("my card is 4111 1111 1111 1111 and my PIN is 2468, freeze the card ending 1111 on PB10000026")
    assert removed and "4111" not in text and "2468" not in text
    assert "ending 1111" in text and "PB10000026" in text  # last four digits and account numbers are kept
    assert withhold_secrets("What are my balances?") == ("What are my balances?", False)


@pytest.mark.parametrize("text", ["my pin is: 1234", "PIN number is 4821", "pin code 4821", "pin, 1234", "pin is 1 2 3 4", "my password is hunter2", "cvv 123"])
def test_secrets_are_withheld_however_they_are_introduced(text):
    from app.services.agent import withhold_secrets
    cleaned, removed = withhold_secrets(text)
    assert removed and not any(ch.isdigit() for ch in cleaned) and "hunter2" not in cleaned


@pytest.mark.parametrize("text", ["How many wrong PIN tries before lockout?", "How do I reset my password?", "transfers between 2026-12-01 2026-12-28",
                                  "Send $1,200.00 to PB10000026", "dispute TR-797C5BF8 please"])
def test_ordinary_questions_are_left_alone(text):
    from app.services.agent import withhold_secrets
    assert withhold_secrets(text) == (text, False)


def test_one_visitor_cannot_use_up_the_support_chat_for_everyone(conn):
    from app.services import chat
    for _ in range(chat.VISITOR_PER_MINUTE):
        chat.take_public_turn(conn, "visitor-a")
    with pytest.raises(TooManyRequests, match="Wait a minute"):
        chat.take_public_turn(conn, "visitor-a")
    chat.take_public_turn(conn, "visitor-b")  # someone else is not affected


def test_wrong_passwords_from_a_stranger_do_not_lock_out_the_real_customer(conn, bank):
    from app.errors import NotAuthenticated
    from app.services import auth
    from tests.conftest import PASSWORD
    user = bank.user()
    email = conn.execute("SELECT email FROM users WHERE id = %s", (user.id,)).fetchone()["email"]
    for _ in range(5):
        with pytest.raises(NotAuthenticated, match="do not match"):
            auth.login(conn, email, "wrong-password", "stranger")
    with pytest.raises(NotAuthenticated, match="locked"):
        auth.login(conn, email, PASSWORD, "stranger")       # the stranger is locked, even with the right password
    assert auth.login(conn, email, PASSWORD, "customer")["user"]["email"] == email  # the customer is not


def test_guessing_one_login_from_many_addresses_is_still_stopped(conn, bank):
    from app.errors import NotAuthenticated
    from app.services import auth
    from tests.conftest import PASSWORD
    user = bank.user()
    email = conn.execute("SELECT email FROM users WHERE id = %s", (user.id,)).fetchone()["email"]
    for n in range(20):
        with pytest.raises(NotAuthenticated, match="do not match"):
            auth.login(conn, email, "wrong-password", f"address-{n}")
    with pytest.raises(NotAuthenticated, match="locked"):
        auth.login(conn, email, PASSWORD, "address-new")


def test_logging_out_cancels_that_token_only(conn, bank):
    from app.deps import get_current_user
    from app.errors import NotAuthenticated
    from app.security import create_token
    from app.services import auth
    user = bank.user()
    first, second = create_token(user.id, "customer"), create_token(user.id, "customer")
    auth.logout(conn, get_current_user(f"Bearer {first}", conn))
    with pytest.raises(NotAuthenticated, match="logged out"):
        get_current_user(f"Bearer {first}", conn)
    assert get_current_user(f"Bearer {second}", conn).id == user.id
