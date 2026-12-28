"""Fill the database with synthetic demo data.

Creates 20 customers (an everyday account, sometimes a savings account, and a card each), two employees,
one admin, and about four weeks of ordinary transfers. Everything is made up.
The same data is produced on every run because the random seed is fixed.

    python scripts/seed.py            # refuses if the database already has users
    python scripts/seed.py --reset    # wipes all PuffinBank tables first
"""
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.security import hash_password  # noqa: E402
from scripts.migrate import database_url  # noqa: E402

# Demo-only. Printed in the README. Never reuse this anywhere real.
DEMO_PASSWORD = "puffin-demo-2026"

CUSTOMERS = [
    "Ava Lindqvist", "Noah Okafor", "Mia Castellanos", "Liam Petrov", "Zoe Nakamura",
    "Ethan Mbeki", "Isla Fontaine", "Lucas Haddad", "Chloe Jorgensen", "Mason Iyer",
    "Ruby Kowalski", "Owen Tanaka", "Freya Adeyemi", "Caleb Moreau", "Nora Bergstrom",
    "Felix Oyelaran", "Elena Vasquez", "Jonas Whitlock", "Priya Raman", "Theo Galanis",
]
EMPLOYEES = ["Dana Whitfield", "Marcus Abara"]
ADMIN = "Renee Solberg"

TABLES = (
    "llm_calls, audit_log, pending_approvals, disputes, fraud_alerts, "
    "transactions, cards, accounts, users"
)


def email_for(name: str) -> str:
    return name.lower().replace(" ", ".") + "@puffinbank.example"


def seed(url: str, reset: bool) -> None:
    rng = random.Random(2026)
    now = datetime.now(timezone.utc)

    with psycopg.connect(url, prepare_threshold=None) as conn:  # one transaction, commits on exit
        if reset:
            conn.execute(f"TRUNCATE {TABLES}")
        elif conn.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            sys.exit("The database already has users. Use --reset to wipe and reseed.")

        def add_user(name: str, role: str):
            return conn.execute(
                "INSERT INTO users (email, password_hash, full_name, role) "
                "VALUES (%s, %s, %s, %s) RETURNING id",
                (email_for(name), hash_password(DEMO_PASSWORD), name, role),
            ).fetchone()[0]

        for name in EMPLOYEES:
            add_user(name, "employee")
        add_user(ADMIN, "admin")

        # account id -> running balance, worked out in memory and written at the end
        balances: dict = {}
        opened: dict = {}
        number = 10_000_000
        for i, name in enumerate(CUSTOMERS):
            user_id = add_user(name, "customer")
            # Everyone has an everyday (checking) account; every third customer also has savings.
            for account_type in (["checking", "savings"] if i % 3 == 0 else ["checking"]):
                number += rng.randint(11, 97)
                created = now - timedelta(days=rng.randint(60, 400))
                account_id = conn.execute(
                    "INSERT INTO accounts (user_id, account_number, account_type, balance_cents, created_at) "
                    "VALUES (%s, %s, %s, 0, %s) RETURNING id",
                    (user_id, f"PB{number}", account_type, created),
                ).fetchone()[0]
                conn.execute(
                    "INSERT INTO cards (account_id, last4, created_at) VALUES (%s, %s, %s)",
                    (account_id, f"{rng.randint(0, 9999):04d}", created),
                )
                # Savings start larger: $5,000 to $30,000. Everyday: $800 to $9,000.
                low, high = (500_000, 3_000_000) if account_type == "savings" else (80_000, 900_000)
                balances[account_id] = rng.randint(low, high)
                opened[account_id] = balances[account_id]

        # Four weeks of ordinary transfers, oldest first, never overdrawing.
        account_ids = list(balances)
        rows = []
        for n in range(260):
            sender, receiver = rng.sample(account_ids, 2)
            amount = rng.choice([1_250, 2_000, 4_599, 6_000, 12_000, 25_000, rng.randint(500, 60_000)])
            if balances[sender] < amount:
                continue
            balances[sender] -= amount
            balances[receiver] += amount
            when = now - timedelta(days=28) + timedelta(minutes=n * 155 + rng.randint(0, 120))
            rows.append((sender, receiver, amount, "completed", 0.0, f"seed-{n:04d}", when, when))

        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO transactions (from_account_id, to_account_id, amount_cents, status, "
                "fraud_score, idempotency_key, created_at, updated_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                rows,
            )
            cur.executemany(
                "UPDATE accounts SET balance_cents = %s WHERE id = %s",
                [(cents, account_id) for account_id, cents in balances.items()],
            )

        # Money is neither created nor lost by transfers.
        assert sum(balances.values()) == sum(opened.values())

    print(f"Seeded {len(CUSTOMERS)} customers, {len(account_ids)} accounts, "
          f"{len(EMPLOYEES)} employees, 1 admin, {len(rows)} transfers.")


if __name__ == "__main__":
    seed(database_url(use_test=False), reset="--reset" in sys.argv)
