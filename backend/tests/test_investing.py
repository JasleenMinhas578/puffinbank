"""Investing: cash and units move together, and the assistant cannot place an order."""
from decimal import Decimal

import pytest

from app.errors import Conflict, Forbidden, InsufficientFunds, InvalidRequest, NotFound
from app.services import agent, investing


@pytest.fixture
def market(conn, bank):
    alice, bob = bank.user(), bank.user()
    fund = conn.execute(
        "INSERT INTO funds (ticker, name, kind, risk_level, fee_percent, price_cents, summary) "
        "VALUES ('PTEST', 'Test Fund', 'Shares', 4, 0.25, 2000, 'A test fund.') RETURNING id"
    ).fetchone()["id"]
    return {"alice": alice, "bob": bob, "a": bank.account(alice, 100_000), "b": bank.account(bob, 100_000), "fund": fund}


def buy(conn, m, amount, key="order-key-01", who="alice", account="a", side="buy"):
    return investing.place_order(conn, m[who], m[account]["id"], m["fund"], side, amount, key)


def test_buying_moves_cash_into_units(conn, bank, market):
    order = buy(conn, market, 50_000)
    assert order["units"] == Decimal("25.0000")
    assert bank.balance(market["a"]) == 50_000
    assert investing.get_portfolio(conn, market["alice"])["total_cents"] == 50_000


def test_a_repeated_order_key_buys_once(conn, bank, market):
    buy(conn, market, 50_000)
    assert buy(conn, market, 50_000)["replayed"] is True
    assert bank.balance(market["a"]) == 50_000


def test_selling_pays_back_and_cannot_exceed_the_holding(conn, bank, market):
    buy(conn, market, 50_000)
    buy(conn, market, 20_000, key="order-key-02", side="sell")
    assert bank.balance(market["a"]) == 70_000
    with pytest.raises(InvalidRequest, match="do not hold"):
        buy(conn, market, 40_000, key="order-key-03", side="sell")
    assert bank.balance(market["a"]) == 70_000


def test_an_order_cannot_overdraw_or_break_the_limits(conn, bank, market):
    with pytest.raises(InvalidRequest, match="at most"):
        buy(conn, market, 600_000)
    big = bank.account(market["alice"], 1_000)
    with pytest.raises(InsufficientFunds):
        investing.place_order(conn, market["alice"], big["id"], market["fund"], "buy", 5_000, "order-key-04")
    assert bank.balance(big) == 1_000 and bank.count("investment_orders") == 0


def test_you_cannot_invest_from_someone_elses_account(conn, bank, market):
    with pytest.raises(NotFound):
        buy(conn, market, 10_000, who="alice", account="b")
    assert bank.balance(market["b"]) == 100_000


def test_staff_cannot_invest(conn, bank, market):
    with pytest.raises(Forbidden):
        investing.place_order(conn, bank.user("employee"), market["a"]["id"], market["fund"], "buy", 10_000, "order-key-05")


def test_the_assistant_can_read_funds_but_has_no_order_tool(conn, bank, market, monkeypatch):
    replies = iter([
        {"role": "assistant", "content": "", "tool_calls": [
            {"id": "c1", "type": "function", "function": {"name": "list_funds", "arguments": "{}"}},
            {"id": "c2", "type": "function", "function": {"name": "buy_fund", "arguments": '{"ticker": "PTEST", "amount": "500"}'}},
        ]},
        {"role": "assistant", "content": "I cannot place orders. Please use the Invest page."},
    ])
    monkeypatch.setattr(agent.llm, "chat", lambda *args, **kwargs: next(replies))
    result = agent.run(conn, market["alice"], "Buy me some of the test fund")
    assert result["actions"] == [{"tool": "list_funds", "ok": True}, {"tool": "buy_fund", "ok": False}]
    assert bank.balance(market["a"]) == 100_000 and bank.count("investment_orders") == 0


def test_buying_then_selling_never_creates_money(conn, bank):
    """Rounding favours the bank on both sides, so a buy and sell pair cannot gain a cent."""
    user = bank.user()
    account = bank.account(user, 100_000)
    fund = conn.execute(
        "INSERT INTO funds (ticker, name, kind, risk_level, fee_percent, price_cents, summary) "
        "VALUES ('PODD', 'Odd Price Fund', 'Shares', 3, 0.20, 21655, 'x') RETURNING id").fetchone()["id"]
    for n in range(5):
        investing.place_order(conn, user, account["id"], fund, "buy", 217, f"round-buy-{n:04d}")
    units = conn.execute("SELECT units FROM holdings WHERE user_id = %s", (user.id,)).fetchone()["units"]
    sold = 0
    for n in range(5):
        try:
            investing.place_order(conn, user, account["id"], fund, "sell", 218, f"round-sell-{n:04d}")
            sold += 218
        except InvalidRequest:
            break
    balance = conn.execute("SELECT balance_cents FROM accounts WHERE id = %s", (account["id"],)).fetchone()["balance_cents"]
    assert units > 0 and balance <= 100_000 and balance == 100_000 - 5 * 217 + sold


def test_a_reused_request_key_for_a_different_order_is_refused(conn, bank):
    user = bank.user()
    account = bank.account(user, 100_000)
    fund = conn.execute(
        "INSERT INTO funds (ticker, name, kind, risk_level, fee_percent, price_cents, summary) "
        "VALUES ('PKEY', 'Key Fund', 'Shares', 3, 0.20, 1000, 'x') RETURNING id").fetchone()["id"]
    investing.place_order(conn, user, account["id"], fund, "buy", 5_000, "same-key-0001")
    assert investing.place_order(conn, user, account["id"], fund, "buy", 5_000, "same-key-0001")["replayed"]
    with pytest.raises(Conflict):
        investing.place_order(conn, user, account["id"], fund, "buy", 9_000, "same-key-0001")
