"""Fill the database with synthetic demo data.

Creates 20 customers (an everyday account, sometimes a savings account, and a card each), two employees,
one admin, and three months of history: about a thousand ordinary transfers with descriptions, plus the
difficult cases a bank deals with: transfers held by the fraud check (some approved, some rejected, some
still waiting), frozen cards and unfreeze requests, disputes, failed logins, and things the assistant was
asked to do and refused. Everything is made up.
The same data is produced on every run because the random seed is fixed.

    python scripts/seed.py            # refuses if the database already has users
    python scripts/seed.py --reset    # wipes all PuffinBank tables first
"""
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.security import hash_password  # noqa: E402
from app.services.fraud import HOLD_THRESHOLD, TransferFeatures, score_transfer  # noqa: E402
from app.services.fraud_model import as_json  # noqa: E402
from scripts.migrate import database_url  # noqa: E402

# Demo-only. Printed in the README. Never reuse this anywhere real.
DEMO_PASSWORD = "puffin-demo-2026"
DEMO_PIN = "2468"  # demo-only, shared by the demo customers, for the support chat

CUSTOMERS = [
    "Ava Lindqvist", "Noah Okafor", "Mia Castellanos", "Liam Petrov", "Zoe Nakamura",
    "Ethan Mbeki", "Isla Fontaine", "Lucas Haddad", "Chloe Jorgensen", "Mason Iyer",
    "Ruby Kowalski", "Owen Tanaka", "Freya Adeyemi", "Caleb Moreau", "Nora Bergstrom",
    "Felix Oyelaran", "Elena Vasquez", "Jonas Whitlock", "Priya Raman", "Theo Galanis",
]
EMPLOYEES = ["Dana Whitfield", "Marcus Abara"]
ADMIN = "Renee Solberg"

# What people write on a transfer, with a typical amount range in cents.
PURPOSES = [
    ("Rent", 90_000, 180_000), ("Groceries", 2_500, 14_000), ("Dinner split", 1_800, 6_500),
    ("Electricity bill", 6_000, 16_000), ("Phone bill", 3_500, 7_000), ("Birthday gift", 2_000, 10_000),
    ("Concert tickets", 4_500, 18_000), ("Gym membership", 3_000, 6_000), ("Babysitting", 4_000, 12_000),
    ("Car repair", 15_000, 60_000), ("Weekend trip", 8_000, 35_000), ("Coffee", 450, 1_200),
    ("Paying you back", 1_000, 9_000), ("Internet bill", 4_500, 8_000), ("Piano lessons", 5_000, 9_000),
    ("Shared taxi", 900, 3_200), ("Vet bill", 7_000, 28_000), ("Book club", 1_200, 2_500),
]
DISPUTE_REASONS = [
    "I did not make this transfer.", "I sent this twice by mistake.",
    "The amount is wrong. It should have been less.", "I do not recognise the person this went to.",
]
REFUSED = [
    ("send_money", "There is no tool called send_money."),
    ("freeze_card", "No card of yours ends in 4410."),
    ("transfer_funds", "There is no tool called transfer_funds."),
    ("unfreeze_card", "There is no tool called unfreeze_card."),
    ("list_audit_log", "There is no tool called list_audit_log."),
    ("open_dispute", "No transaction of yours has that reference."),
]

# Made-up funds: ticker, name, kind, risk 1 to 5, yearly fee %, price in cents, one-line summary.
FUNDS = [
    ("PCASH", "Puffin Cash Fund", "Cash", 1, "0.10", 10_012, "Short-term deposits. Very small price changes."),
    ("PBOND", "Puffin Bond Fund", "Bonds", 2, "0.20", 9_874, "Government and company bonds. Steadier than shares."),
    ("PBAL", "Puffin Balanced Fund", "Mixed", 3, "0.35", 14_230, "About half bonds and half shares."),
    ("PWORLD", "Puffin World Shares Fund", "Shares", 4, "0.25", 21_655, "Shares in large companies around the world."),
    ("PGREEN", "Puffin Clean Energy Fund", "Shares, one sector", 5, "0.60", 8_340, "Shares in clean-energy companies. Large price swings."),
    ("PSMALL", "Puffin Small Companies Fund", "Shares", 5, "0.55", 17_905, "Shares in smaller companies. Large price swings."),
]

TABLES = (
    "revoked_tokens, support_chat_requests, fraud_models, investment_orders, holdings, funds, "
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

        pin_hash = hash_password(DEMO_PIN)  # one hash reused: bcrypt is slow on purpose

        def add_user(name: str, role: str):
            return conn.execute(
                "INSERT INTO users (email, password_hash, full_name, role, pin_hash) "
                "VALUES (%s, %s, %s, %s, %s) RETURNING id",
                (email_for(name), hash_password(DEMO_PASSWORD), name, role, pin_hash if role == "customer" else None),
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

        account_ids = list(balances)
        owner = dict(conn.execute("SELECT id, user_id FROM accounts").fetchall())
        number_of = dict(conn.execute("SELECT id, account_number FROM accounts").fetchall())
        card_of = {row[0]: (row[1], row[2]) for row in conn.execute("SELECT account_id, id, last4 FROM cards").fetchall()}
        staff = [row[0] for row in conn.execute("SELECT id FROM users WHERE role = 'employee' ORDER BY email").fetchall()]
        audit: list[tuple] = []  # (actor_id, actor_role, action, target_type, target_id, via_agent, detail, when)

        def log(actor, role, action, target_type, target_id, when, detail=None, via_agent=False):
            audit.append((actor, role, action, target_type, str(target_id), via_agent, Jsonb(detail or {}), when))

        # What each account has done so far, kept in memory so every transfer gets the same
        # facts the live check would have had: usual amount, known payees, recent speed.
        sent: dict = {a: [] for a in balances}      # amounts of completed transfers
        payees: dict = {a: set() for a in balances}

        def facts(sender, receiver, amount, last_hour=0):
            usual = sum(sent[sender]) // len(sent[sender]) if sent[sender] else 0
            return TransferFeatures(amount, balances[sender], balances[receiver], new_payee=receiver not in payees[sender],
                                    transfers_last_hour=last_hour, typical_amount_cents=usual)

        def add_transfer(sender, receiver, amount, status, score, key, when, purpose, updated=None, features=None, label=None):
            return conn.execute(
                "INSERT INTO transactions (from_account_id, to_account_id, amount_cents, status, fraud_score, "
                "idempotency_key, description, created_at, updated_at, features, fraud_label) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
                (sender, receiver, amount, status, score, key, purpose, when, updated or when,
                 Jsonb(as_json(features)) if features else None, label),
            ).fetchone()[0]

        # 1. Three months of ordinary transfers, oldest first, never overdrawing.
        #    Each account pays the same few people most of the time, as real people do.
        friends = {a: rng.sample([x for x in account_ids if owner[x] != owner[a]], 5) for a in account_ids}
        DAYS, COUNT = 90, 1100
        ordinary = 0
        for n in range(COUNT):
            sender = rng.choice(account_ids)
            receiver = rng.choice(friends[sender])
            purpose, low, high = rng.choice(PURPOSES)
            amount = rng.randint(low, high)
            if balances[sender] - amount < 20_000:
                continue
            when = now - timedelta(days=DAYS) + timedelta(minutes=n * (DAYS * 1440 // COUNT) + rng.randint(0, 100))
            # People move money between 7 in the morning and 11 at night.
            when = when.replace(hour=rng.randint(7, 22), minute=rng.randint(0, 59))
            if when >= now:
                continue
            features = facts(sender, receiver, amount)
            score = score_transfer(features).score
            if score >= HOLD_THRESHOLD:
                continue  # ordinary history only; held cases are written below
            txn = add_transfer(sender, receiver, amount, "completed", score, f"seed-{n:04d}", when, purpose, features=features)
            balances[sender] -= amount
            balances[receiver] += amount
            sent[sender].append(amount)
            payees[sender].add(receiver)
            log(owner[sender], "customer", "transfer.completed", "transaction", txn, when, {"amount_cents": amount, "to_account_number": number_of[receiver]})
            ordinary += 1

        # 2. The difficult cases. Two kinds of unusual transfer, written with the truth about each:
        #    fraud:   a taken-over account sends most of its balance to a stranger, often in a burst.
        #    genuine: a real customer makes a rare large payment (a deposit, a car), usually to someone they know.
        #    The rules hold some of each. An employee rejects the fraud and approves the genuine ones.
        #    A little fraud slips through under the threshold, and is confirmed later by a dispute.
        counts = {"fraud_caught": 0, "fraud_missed": 0, "genuine_held": 0, "genuine_passed": 0}

        def unusual(n, days_ago, fraud, leave_open=False, sender=None):
            sender = sender or rng.choice([a for a in account_ids if balances[a] >= 150_000])
            strangers = [x for x in account_ids if owner[x] != owner[sender] and x not in payees[sender]]
            if fraud:
                receiver = rng.choice(strangers)
                amount = int(balances[sender] * rng.uniform(0.3, 0.97))
                last_hour = rng.choice([0, 0, 1, 2, 3, 4, 5])
                purpose = rng.choice(["Urgent", "Investment", "Refund", "Loan", ""])
            else:
                receiver = rng.choice(list(payees[sender]) or strangers) if rng.random() < 0.75 else rng.choice(strangers)
                amount = int(balances[sender] * rng.uniform(0.25, 0.85))
                last_hour = rng.choice([0, 0, 0, 0, 1])
                purpose = rng.choice(["House deposit", "Car purchase", "Tuition", "Wedding", "Moving costs"])
            amount = min(amount, 990_000)
            when = now - timedelta(days=days_ago, hours=rng.randint(1, 9), minutes=rng.randint(0, 59))
            features = facts(sender, receiver, amount, last_hour)
            result = score_transfer(features)
            detail = {"amount_cents": amount, "to_account_number": number_of[receiver], "score": result.score}

            if result.score < HOLD_THRESHOLD:
                # Not held: the money moved. If it was fraud, the customer disputes it and it is confirmed.
                txn = add_transfer(sender, receiver, amount, "completed", result.score, f"seed-unusual-{n:03d}", when, purpose, features=features, label=fraud or None)
                balances[sender] -= amount
                balances[receiver] += amount
                log(owner[sender], "customer", "transfer.completed", "transaction", txn, when, detail)
                if fraud:
                    opened_at = min(when + timedelta(days=rng.randint(1, 4)), now - timedelta(hours=2))
                    dispute = conn.execute(
                        "INSERT INTO disputes (transaction_id, opened_by, reason, status, created_at) VALUES (%s, %s, %s, 'resolved', %s) RETURNING id",
                        (txn, owner[sender], "I did not make this transfer.", opened_at)).fetchone()[0]
                    log(owner[sender], "customer", "dispute.opened", "transaction", txn, opened_at, {"dispute_id": str(dispute)})
                else:
                    sent[sender].append(amount)
                    payees[sender].add(receiver)
                counts["fraud_missed" if fraud else "genuine_passed"] += 1
                return

            outcome = "open" if leave_open else "rejected" if fraud else "approved"
            decided = None if leave_open else when + timedelta(minutes=rng.randint(12, 240))
            reviewer = rng.choice(staff) if decided else None
            status = {"open": "held", "approved": "completed", "rejected": "rejected"}[outcome]
            txn = add_transfer(sender, receiver, amount, status, result.score, f"seed-unusual-{n:03d}", when, purpose, decided,
                               features=features, label=None if leave_open else fraud)
            conn.execute(
                "INSERT INTO fraud_alerts (transaction_id, score, reasons, status, reviewed_by, created_at, reviewed_at) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (txn, result.score, Jsonb(result.reasons), outcome, reviewer, when, decided))
            log(owner[sender], "customer", "transfer.held", "transaction", txn, when, detail)
            if outcome == "approved":
                balances[sender] -= amount
                balances[receiver] += amount
                sent[sender].append(amount)
                payees[sender].add(receiver)
            if decided:
                log(reviewer, "employee", f"fraud_alert.{outcome}", "transaction", txn, decided, {"amount_cents": amount})
                counts["fraud_caught" if fraud else "genuine_held"] += 1

        for n in range(150):
            unusual(n, days_ago=rng.randint(3, 88), fraud=n % 5 < 2)   # two in five are fraud
        ava = account_ids[0]  # the first demo customer always has one waiting, so the queue is never empty
        for n, (days_ago, fraud, sender) in enumerate([(2, True, None), (1, False, None), (0, True, ava), (0, True, None), (0, False, None)], start=200):
            unusual(n, days_ago, fraud, leave_open=True, sender=sender)

        # 3. Cards: frozen by the customer or through the assistant, and requests to unfreeze them.
        def approval(account, days_ago, outcome, via_agent):
            card_id, last4 = card_of[account]
            frozen_at = now - timedelta(days=days_ago, hours=rng.randint(2, 10))
            asked_at = frozen_at + timedelta(hours=rng.randint(1, 30))
            if asked_at >= now:
                asked_at = now - timedelta(minutes=rng.randint(20, 90))
            decided_at = asked_at + timedelta(minutes=rng.randint(15, 300)) if outcome != "pending" else None
            reviewer = rng.choice(staff) if decided_at else None
            log(owner[account], "customer", "card.frozen", "card", card_id, frozen_at, {"last4": last4}, via_agent)
            request = conn.execute(
                "INSERT INTO pending_approvals (requested_for, action, payload, status, decided_by, created_at, decided_at) "
                "VALUES (%s, 'card.unfreeze', %s, %s, %s, %s, %s) RETURNING id",
                (owner[account], Jsonb({"card_id": str(card_id), "last4": last4, "account_number": number_of[account]}), outcome, reviewer, asked_at, decided_at),
            ).fetchone()[0]
            log(owner[account], "customer", "card.unfreeze_requested", "card", card_id, asked_at, {"approval_id": str(request)}, via_agent)
            if decided_at:
                log(reviewer, "employee", f"approval.{outcome}", "approval", request, decided_at, {"action": "card.unfreeze"})
            if outcome == "approved":
                log(reviewer, "employee", "card.unfrozen", "card", card_id, decided_at, {"last4": last4})
            else:
                conn.execute("UPDATE cards SET status = 'frozen', updated_at = %s WHERE id = %s", (frozen_at, card_id))

        for account, days_ago, outcome, via_agent in [(account_ids[4], 58, "approved", False), (account_ids[7], 41, "approved", True),
                                                      (account_ids[9], 27, "rejected", False), (account_ids[12], 14, "approved", True),
                                                      (account_ids[15], 2, "pending", True), (account_ids[18], 1, "pending", False)]:
            approval(account, days_ago, outcome, via_agent)
        lost = account_ids[21]  # frozen and left frozen: a lost card nobody has asked to unfreeze
        conn.execute("UPDATE cards SET status = 'frozen' WHERE id = %s", (card_of[lost][0],))
        log(owner[lost], "customer", "card.frozen", "card", card_of[lost][0], now - timedelta(days=6), {"last4": card_of[lost][1]})

        # 4. Disputes on completed transfers.
        for n, (txn, user_id, when) in enumerate(conn.execute(
            "SELECT t.id, a.user_id, t.created_at FROM transactions t JOIN accounts a ON a.id = t.from_account_id "
            "WHERE t.status = 'completed' AND t.idempotency_key ~ '^seed-[0-9]' ORDER BY t.created_at DESC LIMIT 400"
        ).fetchall()[::57]):
            opened_at = min(when + timedelta(days=rng.randint(1, 6)), now - timedelta(hours=n + 1))
            via_agent = n % 2 == 0
            dispute = conn.execute(
                "INSERT INTO disputes (transaction_id, opened_by, reason, status, created_at) VALUES (%s, %s, %s, %s, %s) RETURNING id",
                (txn, user_id, DISPUTE_REASONS[n % 4], "resolved" if n >= 4 else "open", opened_at),
            ).fetchone()[0]
            log(user_id, "customer", "dispute.opened", "transaction", txn, opened_at, {"dispute_id": str(dispute)}, via_agent)

        # 5. The assistant at work: ordinary lookups, and the requests it refused.
        customers = sorted(set(owner.values()), key=str)
        for n in range(70):
            when = now - timedelta(days=rng.uniform(0, 45))
            user_id = rng.choice(customers)
            action, target_type, target, detail = rng.choice([
                ("agent.get_balance", "account", "own", {}), ("agent.list_transactions", "account", "own", {}),
                ("agent.search_policies", "policy", "search", {"query": rng.choice(["dispute time limit", "overdraft fee", "frozen card", "daily transfer limit", "closing an account"])}),
            ])
            log(user_id, "customer", action, target_type, target, when, detail, True)
        for n, (tool, reason) in enumerate(REFUSED * 2):
            log(rng.choice(customers), "customer", "agent.tool_refused", "tool", tool, now - timedelta(days=n * 3.4 + 0.3), {"reason": reason}, True)
        for days_ago in (29, 17, 6, 1):
            log(rng.choice(customers), "customer", "agent.reply_rejected", "reply", "ungrounded", now - timedelta(days=days_ago, hours=3), {"count": rng.randint(1, 2)}, True)

        # 6. Failed logins: the odd typo, and one burst against a single account.
        emails = [email_for(name) for name in CUSTOMERS]
        for n in range(9):
            name = rng.choice(CUSTOMERS)
            log(None, "customer", "login.failed", "user", email_for(name), now - timedelta(days=rng.uniform(1, 28)))
        burst = now - timedelta(days=3, hours=2)
        for n in range(7):
            log(None, "customer", "login.failed", "user", emails[5], burst + timedelta(seconds=n * 40))
        for n in range(3):
            log(None, "unknown", "login.failed", "user", "admin@puffinbank.example", burst + timedelta(hours=5, seconds=n * 25))

        # 7. Model calls, including failures the second provider covered.
        calls = []
        for n in range(240):
            when = now - timedelta(days=rng.uniform(0, 30))
            user_id = rng.choice(customers)
            if n % 17 == 0:
                calls.append((user_id, "gemini", "gemini-3.5-flash-lite", 0, 0, rng.choice([15000, 15001, 900]), False, rng.choice(["HTTP 429", "ReadTimeout", "HTTP 503"]), when))
                ok = n % 119 != 0
                calls.append((user_id, "groq", "openai/gpt-oss-120b", rng.randint(900, 2600) if ok else 0, rng.randint(40, 300) if ok else 0,
                              rng.randint(500, 2200), ok, None if ok else "HTTP 429", when + timedelta(seconds=15)))
            else:
                calls.append((user_id, "gemini", "gemini-3.5-flash-lite", rng.randint(900, 2600), rng.randint(40, 300), rng.randint(600, 3400), True, None, when))

        # 8. Investing: six made-up funds, and holdings for about half the customers.
        funds = []
        for ticker, name, kind, risk, fee, price, summary in FUNDS:
            funds.append((conn.execute(
                "INSERT INTO funds (ticker, name, kind, risk_level, fee_percent, price_cents, summary) VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
                (ticker, name, kind, risk, fee, price, summary),
            ).fetchone()[0], ticker, price))
        first_account = {}
        for account in account_ids:
            first_account.setdefault(owner[account], account)
        for n, user_id in enumerate(first_account):
            if n % 2:
                continue
            for fund_id, ticker, price in rng.sample(funds, rng.randint(1, 3)):
                amount = rng.choice([25_000, 50_000, 100_000, 150_000])
                units = round(amount / price, 4)
                when = now - timedelta(days=rng.randint(5, 80))
                conn.execute("INSERT INTO holdings (user_id, fund_id, units) VALUES (%s, %s, %s)", (user_id, fund_id, units))
                conn.execute(
                    "INSERT INTO investment_orders (user_id, account_id, fund_id, side, amount_cents, units, price_cents, idempotency_key, created_at) "
                    "VALUES (%s, %s, %s, 'buy', %s, %s, %s, %s, %s)",
                    (user_id, first_account[user_id], fund_id, amount, units, price, f"seed-order-{n:02d}-{ticker}", when),
                )
                log(user_id, "customer", "investment.bought", "fund", ticker, when, {"amount_cents": amount, "units": str(units)})

        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO audit_log (actor_id, actor_role, action, target_type, target_id, via_agent, detail, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                audit,
            )
            cur.executemany(
                "INSERT INTO llm_calls (user_id, provider, model, input_tokens, output_tokens, latency_ms, ok, error, created_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                calls,
            )
            cur.executemany(
                "UPDATE accounts SET balance_cents = %s WHERE id = %s",
                [(cents, account_id) for account_id, cents in balances.items()],
            )

        # Money is neither created nor lost by transfers.
        assert sum(balances.values()) == sum(opened.values())
        rows = range(ordinary)

    print(f"Seeded {len(CUSTOMERS)} customers, {len(account_ids)} accounts, "
          f"{len(EMPLOYEES)} employees, 1 admin, {len(rows)} ordinary transfers, {len(audit)} audit entries.")
    print(f"Unusual transfers: {counts}")


if __name__ == "__main__":
    seed(database_url(use_test=False), reset="--reset" in sys.argv)
