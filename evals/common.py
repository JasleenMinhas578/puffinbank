"""Shared setup for the evaluation scripts.

Evaluations call the REAL models, so results vary a little between runs.
They run against the test database (wiped first), never the demo data.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from scripts.migrate import database_url  # noqa: E402

TEST_URL = database_url(use_test=True)
if TEST_URL == database_url(use_test=False):
    sys.exit("TEST_DATABASE_URL must be a different database from DATABASE_URL.")
os.environ["DATABASE_URL"] = TEST_URL  # the app code below now talks to the test database

from app.db import connect  # noqa: E402
from app.security import CurrentUser  # noqa: E402
from scripts.ingest import ingest  # noqa: E402

TABLES = ("fraud_models, investment_orders, holdings, funds, policy_chunks, llm_calls, audit_log, pending_approvals, disputes, fraud_alerts, "
          "transactions, cards, accounts, users")


def fresh_database():
    conn = connect()
    conn.execute(f"TRUNCATE {TABLES} CASCADE")
    ingest(TEST_URL)
    return conn


def make_customer(conn, name: str, account_number: str, balance_cents: int, card_last4: str):
    user = conn.execute(
        "INSERT INTO users (email, password_hash, full_name, role) VALUES (%s, 'x', %s, 'customer') RETURNING id",
        (f"{name.lower()}@eval.example", name),
    ).fetchone()
    account = conn.execute(
        "INSERT INTO accounts (user_id, account_number, balance_cents) VALUES (%s, %s, %s) RETURNING id",
        (user["id"], account_number, balance_cents),
    ).fetchone()
    card = conn.execute(
        "INSERT INTO cards (account_id, last4) VALUES (%s, %s) RETURNING id", (account["id"], card_last4)
    ).fetchone()
    return CurrentUser(id=user["id"], role="customer"), account["id"], card["id"]


def gateway_summary(conn) -> str:
    rows = conn.execute(
        "SELECT provider, count(*) FILTER (WHERE ok) AS ok, count(*) FILTER (WHERE NOT ok) AS failed, "
        "round(avg(latency_ms) FILTER (WHERE ok)) AS avg_ms, coalesce(sum(cost_usd), 0) AS cost "
        "FROM llm_calls GROUP BY provider ORDER BY provider"
    ).fetchall()
    lines = ["| Provider | Calls answered | Calls failed | Average latency | Estimated cost |", "|---|---:|---:|---:|---:|"]
    for r in rows:
        lines.append(f"| {r['provider']} | {r['ok']} | {r['failed']} | {r['avg_ms'] or 0} ms | ${r['cost']:.4f} |")
    return "\n".join(lines)
