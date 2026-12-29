"""Test setup.

Tests run against a real Postgres (the separate Neon test branch), because
the things under test are row locks and check constraints, which a fake
database would not have. Every test starts from empty tables.
"""
import os
import sys
from pathlib import Path

import pytest
from dotenv import dotenv_values

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

_env = dotenv_values(BACKEND.parent / ".env")
TEST_URL = os.environ.get("TEST_DATABASE_URL") or _env.get("TEST_DATABASE_URL")
MAIN_URL = os.environ.get("DATABASE_URL") or _env.get("DATABASE_URL")

if not TEST_URL:
    pytest.exit("TEST_DATABASE_URL is not set. Tests never run against the main database.", 1)
if TEST_URL == MAIN_URL:
    pytest.exit("TEST_DATABASE_URL is the same as DATABASE_URL. Refusing to wipe the main database.", 1)

# Point the app at the test database before any app module is imported.
os.environ["DATABASE_URL"] = TEST_URL
os.environ.setdefault("JWT_SECRET", "test-only-secret-not-used-anywhere-else")

from fastapi.testclient import TestClient  # noqa: E402

from app.db import connect  # noqa: E402
from app.main import app  # noqa: E402
from app.security import CurrentUser, create_token, hash_password  # noqa: E402
from scripts.migrate import migrate  # noqa: E402

TABLES = (
    "revoked_tokens, support_chat_requests, fraud_models, investment_orders, holdings, funds, "
    "policy_chunks, llm_calls, audit_log, pending_approvals, disputes, fraud_alerts, "
    "transactions, cards, accounts, users"
)
# Hashing is slow on purpose, so hash the test password once.
PASSWORD = "test-password"
PASSWORD_HASH = hash_password(PASSWORD)


@pytest.fixture(scope="session", autouse=True)
def _schema():
    migrate(TEST_URL)


@pytest.fixture
def conn(_schema):
    connection = connect()
    connection.execute(f"TRUNCATE {TABLES}")
    yield connection
    connection.close()


@pytest.fixture
def client():
    return TestClient(app)


class Bank:
    """Small helpers for building test data."""

    def __init__(self, conn):
        self.conn = conn
        self._n = 0

    def user(self, role="customer") -> CurrentUser:
        self._n += 1
        row = self.conn.execute(
            "INSERT INTO users (email, password_hash, full_name, role) VALUES (%s, %s, %s, %s) RETURNING id",
            (f"user{self._n}@test.example", PASSWORD_HASH, f"Test User {self._n}", role),
        ).fetchone()
        return CurrentUser(id=row["id"], role=role)

    def account(self, owner: CurrentUser, balance_cents=0, status="active") -> dict:
        self._n += 1
        return self.conn.execute(
            "INSERT INTO accounts (user_id, account_number, balance_cents, status) "
            "VALUES (%s, %s, %s, %s) RETURNING id, account_number",
            (owner.id, f"PBTEST{self._n:04d}", balance_cents, status),
        ).fetchone()

    def card(self, account: dict, last4="4321", status="active") -> dict:
        return self.conn.execute(
            "INSERT INTO cards (account_id, last4, status) VALUES (%s, %s, %s) RETURNING id, last4, status",
            (account["id"], last4, status),
        ).fetchone()

    def balance(self, account: dict) -> int:
        return self.conn.execute(
            "SELECT balance_cents FROM accounts WHERE id = %s", (account["id"],)
        ).fetchone()["balance_cents"]

    def count(self, table: str) -> int:
        return self.conn.execute(f"SELECT count(*) AS n FROM {table}").fetchone()["n"]

    @staticmethod
    def headers(user: CurrentUser) -> dict:
        return {"Authorization": f"Bearer {create_token(user.id, user.role)}"}


@pytest.fixture
def bank(conn):
    return Bank(conn)
