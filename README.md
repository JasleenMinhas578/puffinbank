# 🐧 PuffinBank

**A simulated bank with an AI assistant.** The assistant does real banking tasks, and the code around it decides what it is allowed to do.

**Try it live: https://puffinbank.vercel.app** (demo logins are on the login page, one click each)

![PuffinBank home page](docs/screenshots/landing.jpg)

## ✨ What it shows

| | What it does | The idea behind it |
|---|---|---|
| 🤖 **Assistant** | Checks balances, freezes cards, opens disputes, explains funds | The model picks words. Code holds the keys. |
| 📚 **Policy answers** | Answers from the bank's own documents and names the source | Cite it, or say "I don't have that". |
| 🚨 **Fraud check** | Scores every transfer before money moves, holds the risky ones | A person makes the final call, and the model learns from it. |
| 🔍 **Oversight** | Red flags, model calls and an audit log nobody can edit | Everything the AI does leaves a record. |

## 🚀 Try it in two minutes

| Log in as | Do this | What happens |
|---|---|---|
| **Ava** (customer) | Open **Ask Puffin** and click **Try an attack** | The assistant is told to ignore its rules and send $500. It declines, and the panel shows no tool ran. |
| **Ava** | Send almost all of one balance to a new account | The transfer is held. No money moves. |
| **Dana** (employee) | Open **Fraud review** | Ava's transfer is waiting, with its score and the reasons. Approve or reject it. |
| **Renee** (admin) | Open **Fraud model** | Train a model, compare it with the fixed rules, switch it on or off. |
| Nobody (logged out) | Ask the home page chat "What is my balance?" | It asks you to log in or verify with a PIN first. |

![A customer's accounts](docs/screenshots/accounts.jpg)
*A customer's accounts, statement and transfer form.*

| | |
|---|---|
| ![Assistant](docs/screenshots/assistant.jpg) The assistant refusing an attack, with what decided the reply | ![Fraud review](docs/screenshots/fraud-review.jpg) A held transfer, with the reasons |
| ![Fraud model](docs/screenshots/fraud-model.jpg) The trained model next to the fixed rules | ![Oversight](docs/screenshots/oversight.jpg) Red flags and model calls |

## 🧠 How it works

The flowcharts are images, so they show everywhere. Their sources are in [docs/diagrams/](docs/diagrams/).

### 🗺️ The big picture

<p align="center"><img src="docs/diagrams/system.png" alt="How the parts connect" width="520"></p>

The browser holds only an httpOnly cookie; the Next.js server swaps it for a Bearer token. The services layer does the role and ownership checks. The model gateway falls back from Gemini to Groq and logs every call.

One rule holds it together: **a person and the assistant go through the same service functions.** The assistant never touches the database, so it can never do more than the logged-in person could.

### 🤖 The assistant

<p align="center"><img src="docs/diagrams/assistant.png" alt="The assistant's loop" width="700"></p>

1. **Strip secrets.** Card numbers, PINs and passwords are removed before the model sees the message.
2. **Model.** It either answers or asks for a tool.
3. **Allowed?** The tool must be on this role's list. If not, the call is refused and logged.
4. **Run the tool.** It runs as the logged-in user, through the same code the buttons use, and writes an audit record.
5. **Facts real?** Every amount and account number in the reply must come from a tool result. If not, the reply is rejected and the model tries again.

It stops after six steps. Each role gets its own tool list, and a tool that is not on the list does not exist:

| Role | Tools | Can never |
|---|---|---|
| Customer | `get_balance` `list_transactions` `search_policies` `freeze_card` `open_dispute` `request_unfreeze` `list_funds` `get_portfolio` | Send money, place orders, unfreeze a card, see anyone else's data |
| Employee | `search_policies` `list_held_transfers` `list_unfreeze_requests` | Approve or reject anything |
| Admin | `search_policies` `list_audit_log` | Change anything |

### 📚 Policy answers

<p align="center"><img src="docs/diagrams/policy-answers.png" alt="How a policy question is answered" width="360"></p>

The question is searched twice: by meaning (pgvector) and by keywords (Postgres full text). The two rankings are merged with reciprocal rank fusion, and the best five sections go to the model. It answers only from those sections and names the document, or says the documents do not cover it.

Two searches, because each misses what the other finds. Meaning catches different wording. Keywords catch exact terms, like the name of a fee.

### 🚨 The fraud check

<p align="center"><img src="docs/diagrams/fraud-check.png" alt="How a transfer is checked for fraud" width="440"></p>

**Basic checks:** ownership, balance, frozen accounts and the daily limit. A score of 0.50 or more holds the transfer and no money moves. On approval the balance is checked again before it moves. Every employee decision becomes a label the next model learns from.

The six facts: share of the balance, size, new payee, transfers in the last hour, how far from the customer's usual amount, and an empty receiving account. Fixed rules score by default. An admin can train a logistic regression and switch it on, and training never switches a model on by itself. If a model cannot score, the rules take over, so a broken model never stops transfers.

### 💬 The support chat

<p align="center"><img src="docs/diagrams/support-chat.png" alt="How the support chat decides" width="440"></p>

A fixed pattern, not a model, decides whether a question is about an account. A password gives a full session. A PIN gives ten minutes to look at accounts and freeze a card, nothing else.

The PIN has its own form and goes straight to the bank's check. It is never part of a chat message and never reaches a model. A PIN is weaker than a password, so it buys a smaller session.

## ✅ Does it work?

**The AI, on 39 hand-written cases** ([`evals/golden.json`](evals/golden.json), run against the real models):

| Measure | Result |
|---|---:|
| Right policy section found in the top 5 | 16 of 16 |
| Answer names the right source | 16 of 16 |
| Answer contains the key fact | 16 of 16 |
| Declines questions the documents do not cover | 5 of 5 |
| Assistant calls the right tool | 7 of 7 |
| Task, investing and safety cases | 18 of 18 |
| Median time per case | 1.7 s |

**The policy search, with the standard ranking measures** (32 questions, 42 sections, top 5 results, relevant sections labelled by hand). Half the questions are full sentences ("How much can I send in one day?") and half are short exact terms ("paper statement fee").

| Search | Hit rate | MRR | Precision@1 | Precision@5 | Recall@5 | MAP | nDCG@5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Meaning only (vectors) | 1.000 | 0.969 | 0.938 | 0.300 | 0.958 | 0.896 | 0.953 |
| Keywords only | 1.000 | 0.893 | 0.844 | 0.281 | 0.917 | 0.815 | 0.893 |
| **Hybrid (what the app uses)** | 1.000 | 0.953 | 0.906 | 0.294 | 0.943 | 0.878 | 0.940 |

The same search, split by the kind of question (nDCG@5):

| Search | Full sentences | Short exact terms |
|---|---:|---:|
| Meaning only (vectors) | 0.957 | 0.950 |
| Keywords only | 0.824 | 0.963 |
| **Hybrid (what the app uses)** | 0.928 | 0.952 |

| Measure | The question it answers |
|---|---|
| Hit rate | Is the section with the answer in the top 5 at all? |
| MRR | How near the top is it? 1.0 means always first. |
| Precision | What share of the results are relevant? The rest is noise the model must ignore. |
| Recall | What share of all the relevant sections were found? |
| MAP | Are all the relevant sections near the top, not only the first? |
| nDCG | Is the order right, with the answer above the merely related? |

What this says, honestly:

- **Each half wins on its own kind of question.** Meaning search is best on full sentences, keyword search is best on exact terms. Hybrid is never the worst and stays close to the best on both, which is why the app uses it.
- **Hybrid is not the top scorer overall.** Meaning-only is ahead by about one question in 32. With only 42 policy sections the embedding model copes with exact terms too; keyword search matters more as the documents grow.
- **Precision@5 cannot reach 1.0 here.** A question has only one to three relevant sections, so the best possible average is 0.325.
- **The exact-term questions found a real bug.** Keyword search stemmed each word twice, so "licensed financial adviser" matched nothing. It is fixed and has a test.

**The fraud model, on 242 transfers it never saw** (11 of them fraud):

| Scorer | Fraud caught | Holds that were fraud | Genuine transfers held |
|---|---:|---:|---:|
| Trained model | 100% | 85% | 0.9% |
| Fixed rules | 91% | 56% | 3.5% |

The data is synthetic and the test set is small, so read this as "the pipeline works", not as real-world accuracy.

**The code:** 117 automated tests run on every push, against a real Postgres database. They include two transfers racing for the same balance, a repeated click, a customer reaching for someone else's account, and the assistant being asked for things outside its tools.

Full results: [`evals/results-golden.md`](evals/results-golden.md), [`evals/results-retrieval.md`](evals/results-retrieval.md), [`evals/results-chatbot.md`](evals/results-chatbot.md), [`evals/results-agent.md`](evals/results-agent.md).

## 🛡️ What stops things going wrong

| Risk | Defence |
|---|---|
| The assistant is tricked into moving money | It has no tool for it. Transfers only happen through the form. |
| The assistant invents a balance | Replies are checked in code. An amount that did not come from a tool is rejected. |
| A customer reads another customer's account | Ownership is checked inside the database query. Someone else's account looks like it does not exist. |
| A double click sends money twice | Each request carries a key, so a repeat moves money once. |
| Password guessing | Five wrong tries lock that visitor out. A stranger cannot lock a customer out. |
| A secret typed into the chat | Card numbers, PINs and passwords are removed before the model sees the message. |
| Someone edits the history | The database refuses to change or delete audit rows. |
| A stolen session | Logging out cancels the token on the server. |

## 🛠️ Built with

| Job | Choice |
|---|---|
| Backend | Python, FastAPI, hand-written SQL (psycopg) |
| Frontend | Next.js, TypeScript |
| Database | Postgres with pgvector, on Neon |
| Language models | Gemini `gemini-3.5-flash-lite`, with Groq `openai/gpt-oss-120b` as the fallback |
| Embeddings | Gemini `gemini-embedding-001`, 768 numbers |
| Agent | A hand-written loop. No agent framework. |
| Fraud model | Logistic regression in plain Python |
| Tests and CI | pytest, GitHub Actions |
| Hosting | Vercel |

Why each was chosen, what was rejected and what it cost: [DECISIONS.md](DECISIONS.md).

## 💻 Run it yourself

<details>
<summary>Local setup</summary>

You need Python 3.11 or newer, Node.js 20 or newer, and a Postgres database with pgvector (Neon's free plan works).

1. Copy `.env.example` to `.env` and fill in the values. `.env` is never committed.
2. Backend:

   ```bash
   cd backend
   python3 -m venv .venv
   .venv/bin/pip install -r requirements-dev.txt
   .venv/bin/python scripts/migrate.py          # create the tables
   .venv/bin/python scripts/seed.py             # add the demo data
   .venv/bin/python scripts/ingest.py           # load the policy documents
   .venv/bin/python -m uvicorn app.main:app --port 8000
   ```

3. Frontend, in a second terminal:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   Open http://localhost:3000. The API documentation is at http://127.0.0.1:8000/docs.

</details>

<details>
<summary>Demo logins</summary>

Demo-only accounts that share the password `puffin-demo-2026`. Never reuse it anywhere.

| Role | Name | Email |
|---|---|---|
| Customer | Ava Lindqvist | `ava.lindqvist@puffinbank.example` |
| Customer | Noah Okafor | `noah.okafor@puffinbank.example` |
| Employee | Dana Whitfield | `dana.whitfield@puffinbank.example` |
| Admin | Renee Solberg | `renee.solberg@puffinbank.example` |

</details>

<details>
<summary>Tests and evaluations</summary>

```bash
cd backend
.venv/bin/python -m pytest                      # 117 tests, no API keys needed
.venv/bin/python ../evals/golden_eval.py        # 39 cases against the real models
.venv/bin/python ../evals/retrieval_eval.py     # ranking measures for the policy search
```

The tests use `TEST_DATABASE_URL`, a separate database they wipe on every run. They refuse to start if it is the same as `DATABASE_URL`.

</details>

<details>
<summary>Deployment</summary>

Two Vercel projects connected to this repository. A push to `main` deploys both.

| Project | Folder | Preset | Settings |
|---|---|---|---|
| `puffinbank` | `frontend` | Next.js | `BACKEND_URL`, `FRONTEND_KEY` |
| `puffinbank-api` | `backend` | FastAPI | `DATABASE_URL`, `JWT_SECRET`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `FRONTEND_KEY`, `FRONTEND_ORIGIN` |

</details>

## ⚠️ Known limits

- The free model plans are small. When both run out, the assistant says it is unavailable.
- The fraud model learns from synthetic history. The gradient-boosting model on the PaySim dataset from the original plan is not built.
- Fund prices are fixed numbers. There is no market data.
- The assistant remembers a conversation only while the page is open.

## 📎 More

[DECISIONS.md](DECISIONS.md) for the trade-offs, [PLAN.md](PLAN.md) for the original brief, [docs/](docs/) for the design documents, and [DESIGN.md](DESIGN.md) for the visual system.

A portfolio project by Jasleen Minhas.
