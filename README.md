# PuffinBank

> **Fictional demo, synthetic data.** PuffinBank is not a bank. Every customer, account and dollar in it is made up.

A portfolio project: a small online bank where AI does real work safely.

- A fraud model scores every transfer before money moves and holds suspicious ones for an employee.
- A chatbot answers policy questions from the bank's documents and cites its sources.
- An agent carries out customer requests using only that customer's permissions. Risky actions wait for a human, and every action is logged.

## Status

| Slice | What it covers | Status |
|---|---|---|
| 1. Bank core | Tables and constraints, login, roles, accounts, transfers, tests, design tokens, pages | Working |
| 2. Fraud | Scoring inside transfers, alerts with reasons, employee review queue | Working with interim rules. The PaySim-trained model is waiting on the dataset |
| 3. Chatbot | Policy documents, hybrid search, cited answers | Not started |
| 4. Agent | Tools, approval flow, audit view | Not started |
| 5. Ship | Model gateway, evaluations, design audit, CI | Not started |

## Stack

| Job | Choice |
|---|---|
| Backend | Python, FastAPI, psycopg |
| Frontend | Next.js, TypeScript |
| Database | Postgres with pgvector, on Neon |
| Login | JWT in an httpOnly cookie, bcrypt password hashes |
| Hosting | Vercel (Hobby) |
| Tests | pytest against a real Postgres test database |

Why each was chosen, what was rejected and the trade-offs are in [DECISIONS.md](DECISIONS.md). The full brief is [PLAN.md](PLAN.md), and the design documents are in [docs/](docs/).

## Run it locally

You need Python 3.11 or newer, Node.js 20 or newer, and a Postgres database with pgvector (Neon's free plan works).

1. Copy `.env.example` to `.env` and fill in the values. `.env` is never committed.
2. Backend:

   ```bash
   cd backend
   python3 -m venv .venv
   .venv/bin/pip install -r requirements-dev.txt
   .venv/bin/python scripts/migrate.py          # create the tables
   .venv/bin/python scripts/seed.py             # add the demo data
   .venv/bin/python -m uvicorn app.main:app --port 8000
   ```

   The interactive API documentation is at http://127.0.0.1:8000/docs.

3. Frontend, in a second terminal:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   Open http://localhost:3000.

## Demo logins

These accounts exist only in the seeded demo data. They all share the password `puffin-demo-2026`. **Demo-only: never reuse this password anywhere.**

| Role | Name | Email |
|---|---|---|
| Customer (Everyday and Savings accounts) | Ava Lindqvist | `ava.lindqvist@puffinbank.example` |
| Customer | Noah Okafor | `noah.okafor@puffinbank.example` |
| Employee | Dana Whitfield | `dana.whitfield@puffinbank.example` |
| Employee | Marcus Abara | `marcus.abara@puffinbank.example` |
| Admin | Renee Solberg | `renee.solberg@puffinbank.example` |

The login page has a one-click button for each role.

## Tests

```bash
cd backend
.venv/bin/python scripts/migrate.py --test
.venv/bin/python -m pytest
```

The tests use `TEST_DATABASE_URL`, a separate database that they wipe on every run. They refuse to start if it is the same as `DATABASE_URL`.

What they cover: a successful transfer, insufficient funds, a repeated request key (in sequence and at the same instant), a held transfer, a customer using someone else's account, two transfers racing for the same balance, the database's own constraints, the append-only audit log, login, and role checks.

## What to check by hand

1. Log in as Ava and send $250.00 to an account number from her history. The balance and history update, and the amount is written out in words before you send.
2. Send almost all of the balance in one transfer. It is held, no money moves, and it appears in the employee's Fraud review page (log in as Dana) with a risk score and reasons. Approve or reject it there.
3. Try to send more than the balance. Nothing moves, and the message says so.
4. As Dana, open `/accounts`. Employees have no accounts, so you are sent back to the staff pages.
5. Open `/accounts` while logged out. You are sent to the login page.

## Next steps (out of scope for this version)

Real payments, multiple agents, streaming pipelines, Kubernetes, a churn model, a user-management screen, a cost dashboard, and double-entry bookkeeping for the ledger.
