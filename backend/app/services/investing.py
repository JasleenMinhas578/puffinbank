"""Investing: fictional funds, a customer's holdings, and buy and sell orders.

An order is the same shape of problem as a transfer: cash and units must change
together or not at all. So it uses the same tools: one transaction, a row lock on
the cash account, and a request key that makes a repeated order harmless.

The assistant can read funds and a portfolio. It has no tool that places an order.
"""
from decimal import ROUND_DOWN, ROUND_UP, Decimal
from uuid import UUID

import psycopg
from psycopg.errors import UniqueViolation

from app.errors import Conflict, Forbidden, InsufficientFunds, InvalidRequest, NotFound
from app.security import CurrentUser
from app.services.audit import write_audit

UNIT = Decimal("0.0001")
MAX_ORDER_CENTS = 500_000  # $5,000.00 per order, as the investing policy says


def _require_customer(user: CurrentUser) -> None:
    if user.role != "customer":
        raise Forbidden("Only customers can invest.")


def list_funds(conn: psycopg.Connection) -> list[dict]:
    return conn.execute(
        "SELECT id, ticker, name, kind, risk_level, fee_percent, price_cents, summary FROM funds ORDER BY risk_level, name"
    ).fetchall()


def get_portfolio(conn: psycopg.Connection, user: CurrentUser) -> dict:
    _require_customer(user)
    holdings = conn.execute(
        """
        SELECT f.id AS fund_id, f.ticker, f.name, f.risk_level, f.price_cents, h.units,
               round(h.units * f.price_cents)::bigint AS value_cents
        FROM holdings h JOIN funds f ON f.id = h.fund_id
        WHERE h.user_id = %s AND h.units > 0 ORDER BY value_cents DESC
        """,
        (user.id,),
    ).fetchall()
    orders = conn.execute(
        """
        SELECT o.id, o.side, o.amount_cents, o.units, o.price_cents, o.created_at, f.ticker, f.name
        FROM investment_orders o JOIN funds f ON f.id = o.fund_id
        WHERE o.user_id = %s ORDER BY o.created_at DESC LIMIT 50
        """,
        (user.id,),
    ).fetchall()
    return {"holdings": holdings, "orders": orders, "total_cents": sum(h["value_cents"] for h in holdings)}


def place_order(
    conn: psycopg.Connection, user: CurrentUser, account_id: UUID, fund_id: UUID,
    side: str, amount_cents: int, idempotency_key: str,
) -> dict:
    _require_customer(user)
    if user.limited:
        raise Forbidden("You verified with a PIN, which lets you look and freeze a card. Log in with your password to move money.")
    if side not in ("buy", "sell"):
        raise InvalidRequest("An order is either buy or sell.")
    if amount_cents < 100:
        raise InvalidRequest("The smallest order is $1.00.")
    if amount_cents > MAX_ORDER_CENTS:
        raise InvalidRequest("A single order can be at most $5,000.00.")

    # A repeated request key returns the first order and changes nothing.
    earlier = conn.execute(
        "SELECT id, side, amount_cents, units, price_cents, fund_id, account_id FROM investment_orders WHERE idempotency_key = %s AND user_id = %s",
        (idempotency_key, user.id),
    ).fetchone()
    if earlier:
        if (earlier["side"], earlier["amount_cents"], earlier["fund_id"], earlier["account_id"]) != (side, amount_cents, fund_id, account_id):
            raise Conflict("This request key was already used for a different order.")
        return {k: earlier[k] for k in ("id", "side", "amount_cents", "units", "price_cents")} | {"replayed": True}

    fund = conn.execute("SELECT id, ticker, name, price_cents FROM funds WHERE id = %s", (fund_id,)).fetchone()
    if fund is None:
        raise NotFound("Fund not found.")
    # Rounding always favours the bank, never the customer: a buy gets slightly fewer units,
    # a sell gives up slightly more. Otherwise buy-then-sell could create a cent from nothing.
    units = (Decimal(amount_cents) / Decimal(fund["price_cents"])).quantize(UNIT, rounding=ROUND_DOWN if side == "buy" else ROUND_UP)
    if units <= 0:
        raise InvalidRequest("That amount is too small to buy any of this fund.")

    try:
        return _settle(conn, user, account_id, fund, side, amount_cents, units, idempotency_key)
    except UniqueViolation:
        # Two copies of the same request arrived together. The first one won; nothing else changed.
        raise Conflict("This order is already being placed. Check your orders before trying again.")


def _settle(conn, user, account_id, fund, side, amount_cents, units, idempotency_key) -> dict:
    with conn.transaction():
        # Ownership is part of the query: someone else's account is simply not found.
        account = conn.execute(
            "SELECT id, balance_cents, status FROM accounts WHERE id = %s AND user_id = %s FOR UPDATE",
            (account_id, user.id),
        ).fetchone()
        if account is None:
            raise NotFound("Account not found.")
        if account["status"] != "active":
            raise InvalidRequest("This account is frozen and cannot be used for orders.")

        if side == "buy":
            if account["balance_cents"] < amount_cents:
                raise InsufficientFunds("The balance does not cover this order.")
            conn.execute(
                "INSERT INTO holdings (user_id, fund_id, units) VALUES (%s, %s, %s) "
                "ON CONFLICT (user_id, fund_id) DO UPDATE SET units = holdings.units + EXCLUDED.units",
                (user.id, fund["id"], units),
            )
            conn.execute("UPDATE accounts SET balance_cents = balance_cents - %s, updated_at = now() WHERE id = %s", (amount_cents, account["id"]))
        else:
            held = conn.execute(
                "SELECT units FROM holdings WHERE user_id = %s AND fund_id = %s FOR UPDATE", (user.id, fund["id"])
            ).fetchone()
            if held is None or held["units"] < units:
                raise InvalidRequest("You do not hold that much of this fund.")
            conn.execute("UPDATE holdings SET units = units - %s WHERE user_id = %s AND fund_id = %s", (units, user.id, fund["id"]))
            conn.execute("UPDATE accounts SET balance_cents = balance_cents + %s, updated_at = now() WHERE id = %s", (amount_cents, account["id"]))

        order = conn.execute(
            "INSERT INTO investment_orders (user_id, account_id, fund_id, side, amount_cents, units, price_cents, idempotency_key) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) RETURNING id, side, amount_cents, units, price_cents",
            (user.id, account["id"], fund["id"], side, amount_cents, units, fund["price_cents"], idempotency_key),
        ).fetchone()
        write_audit(conn, user, f"investment.{'bought' if side == 'buy' else 'sold'}", "fund", fund["ticker"],
                    {"amount_cents": amount_cents, "units": str(units)})
    return {**order, "ticker": fund["ticker"], "name": fund["name"], "replayed": False}
