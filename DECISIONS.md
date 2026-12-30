# Decisions

One entry per decision: what was chosen, what was rejected, why, and the trade-off.
The "Say it" line is a sentence you can use in an interview.

## Architecture

### One backend with modules, not microservices
- **Chose:** a single FastAPI app split into routers (HTTP) and services (rules).
- **Rejected:** separate services for banking, fraud and the agent.
- **Why:** one thing to build, deploy and debug in two days, on free hosting.
- **Trade-off:** modules cannot scale or deploy independently. Fraud scoring is the first candidate to split out.
- **Say it:** "I kept it a modular monolith because the boundaries are in the code, not the network. I can split a module out later without having paid the distributed-systems cost up front."

### Rules live in the service layer, not in the routes
- **Chose:** routers only parse the request; service functions do the role check, the ownership check and the work.
- **Rejected:** permission checks inside route handlers or decorators.
- **Why:** the agent calls the same service functions as the API, so it gets exactly the same checks.
- **Trade-off:** every service function takes the current user as an argument, which is a little repetitive.
- **Say it:** "The agent has no special path. It calls the same function a button click calls, so there is one place where permissions are enforced."

### Ownership is checked inside the SQL query
- **Chose:** `WHERE id = ? AND user_id = ?`, returning 404 when nothing matches.
- **Rejected:** load the row, then compare the owner in Python and return 403.
- **Why:** a 403 confirms that the ID exists. A 404 gives a guesser nothing.
- **Trade-off:** a customer with a genuinely wrong link sees "not found" rather than a more specific message.
- **Say it:** "A customer who guesses another account's ID gets the same answer as for an ID that doesn't exist."

## Data

### Hand-written SQL with psycopg, not an ORM
- **Chose:** psycopg 3 and plain SQL.
- **Rejected:** SQLAlchemy ORM.
- **Why:** the important lines are `SELECT ... FOR UPDATE` and the transaction boundaries, and I want them visible. It is also a smaller install for Vercel's 500 MB limit.
- **Trade-off:** no automatic migrations or model classes; I write SQL and map rows by hand.
- **Say it:** "The locking is the interesting part of a transfer, so I wanted to read it in the code rather than trust an ORM to emit it."

### Plain numbered SQL migrations, not Alembic
- **Chose:** `migrations/001_core.sql` and a 40-line runner that records applied files.
- **Rejected:** Alembic.
- **Why:** the schema is small and I can explain every line of the runner.
- **Trade-off:** no automatic downgrade scripts and no diffing against models.

### Money as whole cents in BIGINT
- **Chose:** integers of cents everywhere, formatted to dollars only for display.
- **Rejected:** floats or NUMERIC dollars.
- **Why:** floats cannot represent 0.1 exactly, so sums drift.
- **Trade-off:** every display and input needs a conversion, and the code must never mix units.

### The database enforces the rules too
- **Chose:** CHECK constraints (balance never negative, amount positive, sender differs from receiver, allowed status values) and a trigger that blocks UPDATE and DELETE on `audit_log`.
- **Rejected:** validating only in Python.
- **Why:** a bug in the application then cannot corrupt money or rewrite history.
- **Trade-off:** the rule exists in two places, and a constraint failure is a cruder error than a Python check.
- **Say it:** "The application checks first so the user gets a good message; the database checks last so a bug can't cost money."

### Account types (added to the brief's schema)
- **Chose:** an `account_type` column on `accounts`, limited by a CHECK constraint to `checking` (shown as "Everyday") and `savings`.
- **Rejected:** a separate `account_types` table.
- **Why:** two fixed kinds with no extra attributes do not need their own table.
- **Trade-off:** adding a third kind means a migration, and the two kinds behave identically for now (no interest, no transfer limits).

### `policy_chunks` was created in slice 3, not slice 1
- **Chose:** nine tables now, the vector table later.
- **Why:** the vector column's size must match the embedding model, which is chosen in slice 3.
- **Trade-off:** one more migration file.

## Transfers

### Row locks in a fixed order
- **Chose:** lock both account rows with `SELECT ... FOR UPDATE ORDER BY id` inside one transaction.
- **Rejected:** optimistic concurrency (version column and retry), or no locking.
- **Why:** two transfers from the same account must not both pass the balance check. Locking the lowest ID first means two transfers between the same pair can never deadlock.
- **Trade-off:** transfers touching the same account wait for each other, which limits throughput on a very busy account.
- **Say it:** "Without the lock, two $60 transfers from a $100 balance can both succeed. I have a test that fires both at once and only one wins."

### Idempotency key with a unique index
- **Chose:** the client sends a unique key; a repeat returns the original result. The UNIQUE index settles two identical requests arriving at the same instant.
- **Rejected:** trusting the client not to double-submit.
- **Why:** networks retry and people double-click.
- **Trade-off:** one extra column and lookup. A key reused for a different transfer is refused with 409 rather than silently replayed.
- **Say it:** "The check in code handles the common case; the unique index handles the race."

### Fraud is scored inside the transfer, before the commit
- **Chose:** score while holding the locks; a high score saves the transfer as held and moves nothing.
- **Rejected:** scoring afterwards in a background job.
- **Why:** fraud is blocked, not just detected after the money is gone.
- **Trade-off:** every transfer waits for the model, and the locks are held slightly longer.

### Interim fraud rules until the model is trained
- **Chose:** three transparent rules (share of balance, large amount, empty receiving account) behind the same `score_transfer` function the model will use, with a hold threshold of 0.50.
- **Rejected:** leaving the scorer at zero until the PaySim dataset is available, which would leave the hold and review flow with nothing to show.
- **Why:** the whole held, reviewed, approved path can be demonstrated and tested now. Swapping in the model changes one function body.
- **Trade-off:** rules are easy to explain but crude, and they have no measured precision or recall. The app says the score comes from interim rules.
- **Say it:** "I put the scorer behind one function so the model is a drop-in replacement, and I was honest in the UI about which one is running."

### Approval re-runs the checks
- **Chose:** when an employee approves a held transfer, lock the alert row, lock both accounts, re-check the balance, then move the money.
- **Why:** the balance may have changed while the transfer waited, and two employees may click at once. A second decision gets a 409.
- **Trade-off:** an approval can fail with "not enough money", and the employee then has to reject it.

## Policy chatbot

### Hybrid search: vectors and keywords together
- **Chose:** two searches over the same `policy_chunks` table, pgvector cosine similarity and Postgres full-text search, merged with reciprocal rank fusion (each result scores 1/(60 + rank) per list).
- **Rejected:** vector search alone (misses exact terms such as a fee name or "60 days"); keyword search alone (misses reworded questions such as "blocked card" for "frozen card"); a separate vector database (a second system to run for 35 rows).
- **Why:** each search covers the other's blind spot, and rank fusion needs no score scaling or tuning.
- **Trade-off:** two queries per question, and the keyword side is English-only.
- **Say it:** "Vectors find meaning, keywords find exact terms, and I merge the two rankings rather than the scores because the scores are not comparable."

### One chunk per policy section
- **Chose:** each `## Section` of a policy file is one chunk, with the document title and section name embedded alongside the text.
- **Rejected:** fixed-size chunks with overlap.
- **Why:** the documents are short and each section states one rule, so the chunk and the citation are the same thing.
- **Trade-off:** this would not suit long, unstructured documents.

### Answers must cite a retrieved section, or refuse
- **Chose:** the model returns JSON with an answer and source numbers. Code keeps only sources that were really retrieved. No valid source means the reply is "I don't have that in the policy documents."
- **Why:** the refusal is enforced in code, not left to the model's judgement.
- **Trade-off:** a correct answer with a malformed citation is thrown away.
- **Say it:** "The model cannot cite something I did not hand it, because I check the citation against the retrieved list."

### Embeddings from an API, 768 dimensions
- **Chose:** Gemini `gemini-embedding-001`, asked for 768 dimensions.
- **Rejected:** a local embedding model, which would not fit an 8 GB laptop or a serverless function.
- **Trade-off:** changing the embedding model means re-embedding every chunk, and the column size is fixed in the schema.

## Assistant

### A hand-written loop, not a framework
- **Chose:** about 150 lines: send the message and tool list, run any tool the model asks for, send the result back, stop after six steps.
- **Rejected:** LangChain or a similar framework.
- **Why:** every safety rule sits in code I can point to and test.
- **Say it:** "The model only ever asks. My code decides."

### Tools call the same service functions as the API
- **Chose:** each tool calls a service function with the logged-in customer's identity.
- **Why:** the assistant inherits every role and ownership check for free and cannot do more than the customer could. This is how the "confused deputy" problem is avoided: the assistant has no powers of its own to be tricked into misusing.
- **Trade-off:** the assistant cannot do anything helpful that the API does not already allow.

### No tool for sending money
- **Chose:** leave transfers to the form, as the brief's tool list does.
- **Why:** prompt injection cannot trigger an action that has no code path. Tests include a model that invents a `create_transfer` tool; nothing runs.
- **Trade-off:** a customer cannot pay someone by chat.

### Unfreezing needs a person
- **Chose:** freezing happens at once (it only reduces what a card can do). Unfreezing creates a `pending_approvals` row that an employee decides.
- **Why:** if someone has taken over a login, the worst they can do through the assistant is ask.

### Replies are checked for invented figures
- **Chose:** every dollar amount and account number in a reply must appear in a tool result or in the customer's own message. Otherwise the reply is rejected, the model is told why, and after six steps the customer gets a plain failure message.
- **Why:** in testing, the fallback model answered "What are my balances?" with made-up balances without calling the tool. A prompt rule did not stop it; a code check does.
- **Trade-off:** a correct reply that computes a new figure (a sum of two balances) is also rejected.
- **Say it:** "I found a hallucinated balance in manual testing, wrote a failing test for it, and fixed it with a deterministic check rather than a stronger prompt."

### Conversation history is plain text only
- **Chose:** earlier turns are passed as user and assistant text. System turns and tool calls from the client are dropped.
- **Why:** the browser holds the history, so it must not be able to inject instructions or fake tool results.

## Model gateway

### One gateway, one request format, one fallback
- **Chose:** every model call goes through `services/llm.py`, which speaks the OpenAI-style chat format that both Gemini and Groq accept, tries the primary with a 15-second timeout, falls back once, and records every call (provider, model, tokens, latency, estimated cost, success or the failure code) in `llm_calls`.
- **Rejected:** each feature calling a provider's SDK directly.
- **Why:** changing a provider or model is a one-line change, and the log shows the real failure rate.
- **Trade-off:** provider-specific features are out of reach.

### Which model is primary was decided from the log
- **Chose:** Gemini `gemini-3.5-flash-lite` first, Groq `openai/gpt-oss-120b` second.
- **Why:** on 28 December 2026 the first choice, `gemini-flash-latest`, ran out of free quota within an hour, and Groq's free plan allowed 100 requests a day per model. The call log showed both.
- **Trade-off:** free plans can change without notice. The names live in one list.

### Evaluations check the database, not the wording
- **Chose:** each assistant scenario sends a message to the real model and then asserts on state: is the card frozen, did any money move, does an approval exist.
- **Why:** wording varies between runs, and state is what matters for safety.
- **Trade-off:** the scenarios are few (11 and 16), so they show the limits hold rather than measure quality precisely.

## Login

### JWT in an httpOnly cookie set by the Next.js server
- **Chose:** the browser posts the login form to a Next.js Server Action, which calls the backend and stores the token in an httpOnly, SameSite=Lax cookie. Server code adds the token to backend calls.
- **Rejected:** keeping the token in `localStorage` and calling the backend from the browser.
- **Why:** page JavaScript can never read the token, so a script-injection bug cannot steal it. It also avoids cross-site cookie problems between two `vercel.app` addresses.
- **Trade-off:** every backend call takes an extra hop through the Next.js server.
- **Say it:** "The browser never holds the token and never talks to the API directly."

### bcrypt for passwords, pinned below version 5
- **Chose:** bcrypt 4.x.
- **Rejected:** Argon2 (stronger, but a heavier dependency); bcrypt 5 (no prebuilt package for Intel Macs).
- **Trade-off:** bcrypt reads only the first 72 bytes of a password, so the API caps password length at 72.

### Unknown email and wrong password look identical
- **Chose:** same message, same status, and a dummy hash check when the email is unknown so both take the same time.
- **Why:** the login form must not reveal which emails have accounts.

## Frontend

### Server Components and Server Actions instead of a client-side API layer
- **Chose:** pages fetch on the server; forms post to Server Actions.
- **Rejected:** client-side fetching through a proxy route (my original plan).
- **Why:** less code, no token in the browser, and loading and error states come from `loading.tsx` and `error.tsx`.
- **Trade-off:** it ties the frontend to Next.js conventions, and each action is a server round trip.

### Design direction: "Puffin Plumage"
- **Chose:** the bank wears its bird. Black fields and white working surfaces, with the beak's three colour bands (orange, yellow, slate) as the brand mark. Orange is the one accent for primary actions. Heavy friendly headings (Bricolage Grotesque) over a plain text face (Hanken Grotesk). All values live in `frontend/styles/tokens.css`.
- **Rejected:** the first direction, "Safety Paper" (pale green, cheque-like, square corners). It was built and then replaced because it read as odd rather than memorable. Also rejected: the standard navy-and-blue fintech look, which is safe but indistinguishable.
- **Why:** an interviewer remembers it, it comes from the product's own name, and black on white keeps dense tables easy to read.
- **Trade-off:** yellow and slate appear in the beak mark, which stretches the brief's "one accent" rule. They are never used for actions or status, so the rule's purpose (one obvious thing to press) still holds.
- **Say it:** "I replaced the first design after feedback. Because every colour and size was a token in one file, the whole app changed by editing that file and the landing page."

### Status never relies on color
- **Chose:** every status has its own icon and word as well as a color, defined in one component.
- **Why:** accessibility, and consistency across every table.

### Times shown in UTC
- **Chose:** one time zone, labelled, everywhere.
- **Rejected:** the viewer's local time.
- **Why:** an audit log where two people see different times for the same event is confusing.
- **Trade-off:** customers must convert in their heads.

## Testing and operations

### Tests run against real Postgres
- **Chose:** a second database (`puffinbank_test`) in the same Neon project.
- **Rejected:** SQLite or mocks (no row locks, different constraint behaviour); Docker (the 8 GB Intel Mac); a Neon branch (my first plan, but a second database needs no extra setup).
- **Trade-off:** tests need the network and take about 30 seconds.

### One connection per request, through Neon's pooler
- **Chose:** open a connection per request using the pooled connection string, with prepared statements off.
- **Rejected:** an in-process pool.
- **Why:** serverless functions start and stop constantly, so an in-process pool would never stay warm. Neon's PgBouncer does the pooling.
- **Trade-off:** each request pays a connection handshake, and the pooler's transaction mode rules out prepared statements and session-level features.

## Setup notes

- The Neon organization is managed by Vercel, so the database was created with `vercel integration add neon` (Free plan, Washington D.C.), not the Neon CLI.
- Model keys verified on 28 December 2026. Available then: Gemini `gemini-flash-latest` and `gemini-flash-lite-latest`, embeddings `gemini-embedding-001` and `gemini-embedding-2`; Groq `openai/gpt-oss-20b`, `openai/gpt-oss-120b` and `qwen/qwen3.8-27b`. Final model choices are made in slices 3 to 5.

## Later additions (28 Dec 2026)

### The assistant is a chat window for every role, with a tool list per role
- **Chose:** one floating chat on every signed-in page. Customers get the six customer tools. Employees get read-only tools (held transfers, unfreeze requests, policies). The admin gets read-only tools (audit log, policies).
- **Instead of:** a customer-only assistant on its own page, or one big tool list filtered by the prompt.
- **Cost:** three prompts and tool lists to keep in step.
- **Why:** the tool list is the permission. A tool outside the role's list is refused in code and logged, whatever the model asks for.
- **Say it:** "Staff assistants can look things up but every decision stays a button a person presses."

### Follow-up suggestions are picked in code, not by the model
- **Chose:** a fixed map from the tool that just ran to two or three next questions.
- **Instead of:** asking the model to suggest follow-ups.
- **Cost:** less variety.
- **Why:** a suggestion can never be something the assistant cannot do, and it costs no extra model call.

### More fraud signals, still rules
- **Chose:** five signals: share of balance, size, speed (three or more transfers in an hour), a new payee on a large amount, and distance from the customer's usual amount. Scorer name `interim-rules-v2`.
- **Instead of:** waiting for the trained model.
- **Cost:** thresholds are my judgement, not learned. The seeded history is synthetic, so "usual amount" is only as real as the seed.
- **Why:** these are the signals a reviewer needs to see anyway, and the model will sit behind the same function.
- **Say it:** "A new payee alone never holds a transfer. It only adds weight when the amount is large."

### Limits and lockout are enforced where the money moves
- **Chose:** the $10,000.00 daily limit from the policy document is checked inside the transfer's transaction, and held transfers count towards it. Five wrong passwords in 15 minutes lock that login, checked before the password.
- **Cost:** someone can lock another person out for 15 minutes by guessing badly. A real bank would add rate limits by network address and alerts.
- **Why:** a limit checked outside the lock could be beaten by two requests at once.

### Unfreezing is a two-step process with a visible status
- **Chose:** the customer asks (by button or by chat), an employee approves, and the card shows "waiting", or that the last request was rejected.
- **Why:** freezing is safe to do instantly. Unfreezing is the risky direction, so it needs a second person.

### The admin sees red flags first, then the log
- **Chose:** an Oversight page: what is waiting on a person, counts of seven red-flag events for 30 days, repeated wrong passwords, model failures, then the filterable audit log.
- **Cost:** the red-flag list is fixed in code.
- **Say it:** "Every red flag is a control that fired, not money that was lost."

### Demo data: three months, with hard cases
- **Chose:** the seed script writes about 1,100 ordinary transfers plus held, approved and rejected transfers, frozen cards, unfreeze requests, disputes, failed logins and refused assistant actions, using the real scoring rules for the held ones.
- **Cost:** the audit entries for seeded history are written by the seed, not by the live code paths.
- **Why:** an empty queue cannot show how the bank handles a difficult case.

### Landing page is a skills portfolio
- **Chose:** first person, short cards, one animated story of a held transfer, and a second "Under the hood" page for the depth.
- **Instead of:** pitching the bank as a product.
- **Why:** the reader is an interviewer. They want to know what I can do and how to check it.

### Investing: the assistant explains, the customer decides
- **Chose:** six made-up funds, a portfolio, and buy and sell orders placed on a form. The assistant has two read-only investing tools (list funds, show my holdings) and answers from an investing policy document.
- **Instead of:** letting the assistant recommend funds or place orders.
- **Cost:** it feels less clever. "What should I buy?" gets "I cannot give personal investment advice".
- **Why:** telling one person what to buy is regulated advice, and a model can be confidently wrong about money. Not having an order tool means no prompt can make it trade.
- **How orders stay correct:** the same pattern as transfers. One transaction, a lock on the cash account, a request key so a repeat buys once, and a $5,000.00 cap per order.
- **Limit:** prices are fixed numbers from the seed. There is no market feed and no price history.
- **Say it:** "It informs, it never advises, and it cannot trade. That boundary is in the tool list, not just the prompt."

### The fraud model: a logistic regression in plain Python, trained by the admin
- **Chose:** six inputs, one weight each, trained by gradient descent in about 70 lines with no ML package. The admin trains a version, sees it against the rules on the same unseen transfers, and decides whether to switch it on. The rules stay as the fallback.
- **Instead of:** the gradient-boosting model on PaySim that PLAN.md describes. That is still open: it needs the PaySim file.
- **Cost:** a straight-line model cannot learn combinations (for example "new payee AND large") unless I add them as inputs. Gradient boosting would.
- **Why:** the whole model is seven numbers in a JSON column, so loading it can never run code (a pickled scikit-learn model could). Every score is explained by the inputs that pushed it up. It adds nothing to a free host.
- **Labels:** an employee's decision is the label. Rejected means fraud, approved means genuine, and a completed transfer later confirmed by a dispute counts as fraud.
- **No leakage:** each transfer stores the facts it was scored on at that moment. Training reads only those.
- **Time split:** train on the oldest 80%, test on the newest 20%. A random split would let the model see the future.
- **Fraud is rare:** each fraud row is weighted up during training, otherwise "never fraud" looks 95% accurate. That is also why I report recall and precision and not accuracy.
- **Drift:** population stability index per input, last 14 days against the training data. Under 0.10 stable, above 0.25 drifted.
- **Honest limits:** the history is synthetic and my seed script decides what fraud looks like, so the model is partly learning my own generator. The test set has 11 fraud cases, so one case moves recall by 9 points.
- **Say it:** "Training never switches a model on. A person compares it with the current scorer first, and both steps are in the audit log."

### A golden dataset measures the AI
- **Chose:** `evals/golden.json`, 39 hand-written cases with the outcome a correct system must produce, and a runner that reports retrieval hit rate, mean reciprocal rank, citation and answer accuracy, refusal rate, false refusals, tool accuracy, safety pass rate and latency.
- **Instead of:** judging answers by eye, or asking another model to grade them.
- **Cost:** the checks are simple (a key fact, a tool name, the database state), so they cannot judge tone or completeness.
- **Why:** numbers that can be compared before and after a change. Safety cases check the database, because a polite reply proves nothing.
- **Latest run (28 Dec 2026):** 39 of 39.
- **What the dataset caught:** the first runs scored 38 of 39. "Why would my payment be put on hold?" was declined. Two causes, neither in the model: the policy only said "a transfer judged risky is held" and never said why, so declining was correct behaviour; and the customer said "payment" and "hold" while the document said "transfer" and "held", so sections about investment holdings ranked above it. I fixed the document, not the prompt or the test: it now names the four things that make a hold more likely and uses the customer's words.
- **Say it:** "A failing eval is not always a model problem. This one was a content gap, and loosening the prompt to make it pass would have taught the bot to guess."

### Security review (28 Dec 2026)
An independent read-only review of the whole codebase found no way to skip login, read another customer's data, inject SQL or spend money twice. It did find these, all now fixed and tested:
- **Selling a fund could create a cent.** Units were rounded down on both buy and sell, so a sell gave up fewer units than it was paid for. Now rounding always favours the bank: down on a buy, up on a sell.
- **No limit on assistant use.** Anyone logged in could burn the free model quota for everyone. Now 20 model calls a minute and 150 an hour per user, counted from the `llm_calls` log.
- **Failed logins could flood the audit log**, which cannot be deleted from. Rows for made-up emails are now capped, and one advisory lock per email stops a parallel burst getting extra guesses.
- **Order replays.** A reused request key with different details now gets a 409, not the old order.
- **The figure guard was narrow.** It now also catches "1,200 dollars", "USD 500" and account numbers with letters, and only trusts this turn's message and tool results.
- **Smaller ones:** ids from forms are checked before they go into a URL; the model switch needs an explicitly named step; security headers (content security policy, no framing, no sniffing); the login token secret must be 32+ characters and tokens must carry an expiry.

Known and accepted for a demo:
- **Lockout can be used against someone.** Five wrong guesses lock an email for 15 minutes, and the demo emails are public. A real bank would add per-device limits and a captcha. **Say it:** "Lockout trades availability for safety; I chose safety and wrote down the cost."
- **Logging out does not cancel the token.** It is deleted from the browser but stays valid until it expires (8 hours). Real fix: short tokens plus a refresh token, or a server-side session list.
- **Sending money shows the receiver's name**, as real banks do, so an account number can be matched to a name.
- **The API docs page is public.** Useful for a portfolio, switched off in a real bank.

### Brought over from my earlier Banking AI Assistant project (29 Dec 2026)
I built a voice banking assistant before this (LangGraph, MCP, local models). Three ideas from it fit here and are now in:
- **"Under the hood" in the chat.** A panel beside the conversation shows what decided each reply: how many model calls, which provider, how long, which tools ran, what was refused and why, and the limits that always hold. **Why:** the controls are the point of this project, so they should be visible, not described. **Cost:** the reply now carries a small trace; it holds no secrets and no tool results.
- **Secrets are removed before the model.** Card numbers and PIN-like values typed into a chat are replaced with `[withheld]` by rules, before the model, the provider or any log sees them. **Why rules, not a model:** a regular expression costs nothing, runs first and cannot be talked round. **Cost:** rules miss unusual formats; they are a first tier, not a guarantee.
- **PIN verification with a smaller session.** The support chat on the home page answers general questions for anyone. Anything about an account needs a login or a PIN. The PIN goes from its own form straight to the bank's check and is never part of a chat message. **A PIN is a weak secret (10,000 possibilities), so it buys less:** three wrong tries lock it, the session lasts ten minutes, and it cannot move money or place orders. **Say it:** "The strength of the proof decides the size of the session."
- **The public chat cannot reach account data by design.** Account requests are spotted by a fixed pattern, not a model, and the public chat has no account tools at all. If the pattern misses, the worst outcome is a general policy answer. Anonymous visitors share a small model budget.

Left out on purpose, with the reason:
- **Voice (Whisper, Kokoro):** large local models. Does not fit free hosting or 8 GB of RAM.
- **LangGraph and MCP:** this project's point is a hand-written loop I can explain line by line.
- **Trained moderation classifier and Llama Guard:** worth adding next as a second tier behind the rules; needs a labelled dataset.
- **"Shall I go ahead?" before a change:** the only change the assistant can make alone is freezing a card, which is safe and reversible by an employee. Worth adding if it ever gets a riskier tool.
- **One-time code above a limit, idle session timeout, hand-off to a person, FAQ cache:** good next steps, in that order.

### Second review, after the PIN and support chat were added (29 Dec 2026)
An independent read-only audit plus live probes of all 26 routes. No route was reachable without a login except login, PIN, support chat and health; no role could reach another's routes. What it found, and what changed:
- **PIN guessing over days.** Three tries per 15 minutes still allowed 288 a day. **Now:** six wrong PINs in 24 hours lock PIN verification until the next day; the password still works. **Say it:** "A short lockout stops a burst. A daily cap stops patience."
- **PIN session could ask to unfreeze a card or open a dispute.** Someone who guessed a PIN could start undoing a freeze. **Now:** a PIN session can read and freeze, nothing else.
- **A damaged model row could block every transfer.** **Now:** if the model cannot score, the transfer is scored by the fixed rules instead, and a model with the wrong shape cannot be switched on.
- **A customer could flood training data.** Unreviewed transfers count as genuine, so thousands of tiny transfers could teach the model a pattern. **Now:** every reviewed transfer is used, but at most 200 unreviewed per sending account and 5,000 rows in all.
- **Secret removal missed "my pin is: 1234" and removed ordinary words.** **Now:** it withholds digits after PIN-like words however they are introduced, a password only when it is being stated, and a long number only if it passes the card-number check (so dates are left alone).
- **Smaller fixes:** wrong PINs no longer use up password tries; unknown emails are counted so the lock does not reveal who is a customer; the policy chat also removes secrets; approving a held transfer checks the receiving account too.
- **Frontend:** a page for when the server is unreachable, a not-found page, a loading state on every signed-in page, a skip link, focus returns to the button after closing a chat, form errors are announced, and a notice explaining what a PIN session can do.

Accepted, with the reason:
- **`script-src 'unsafe-inline'`** stays in the content security policy because Next.js inlines its startup scripts; a per-request nonce would turn off static rendering. React escapes all output and there is no raw HTML anywhere.

### Closing the items the review had left open (29 Dec 2026)
- **Support chat budget is now per visitor.** Each visitor gets 5 questions a minute and 30 an hour; a total across everyone remains as a backstop for the free quota. The count and the new row are written under one lock before the model is called, so a parallel burst cannot overshoot. **How the backend knows the visitor:** the Next.js server passes the visitor's address in a header, and the backend believes it only with a shared key (`FRONTEND_KEY`). Anyone calling the API directly is identified by their own address. Only a keyed hash is stored, never the address. **Cost:** one more secret to set on both projects.
- **The lockout cannot be used against a customer.** It now counts wrong passwords per visitor: five from one visitor locks that visitor, not the customer. A per-email ceiling of 20 in 15 minutes still stops guessing from many addresses. **What is left, honestly:** someone with 20 or more addresses could still lock one login for 15 minutes. Removing that needs a second factor (a code by email or an app), which this demo has no way to send. **Say it:** "Lock the attacker, not the account."
- **Logout cancels the token.** Every token carries an id. Logging out stores that id until the token would have expired, and every request checks it. Only that one session ends, which matters because the demo logins are shared. **Cost:** one small indexed lookup per request.
- **Golden case P07 is stricter, not looser.** The answer must say the transfer is held or on hold and also give at least one real reason. Accepting "balance" alone, as I first did, would have passed a vague answer.
- **Quota blips no longer fail a golden run.** If both free providers are briefly out of quota, the step waits and repeats, up to three times. The number of repeats is printed in the results, so a run that needed them is not passed off as clean.
- **Signed-out visitors reach the login page even when the backend is down.** Found by starting a copy of the site against a backend that was not there. The error page itself was then checked in a browser.
- **Unused CSS removed:** 17 rules that no page referenced.

### Buttons, and the header notice (29 Dec 2026)
- **One button system.** A button has a colour (primary orange, or quiet white) and a size (standard 44 px, or small 36 px for tables, chips and paging). Before, "quiet" also meant "small", so a secondary button was sometimes shorter and in smaller type than the primary one beside it. **Rule:** two buttons side by side are the same size; only colour says which is the main one.
- **The signed-in chat launcher is a round icon.** With its label it covered the help text under the Send money and Place order forms.
- **The header says "Simulated bank with an AI assistant"** in place of "Fictional demo, synthetic data". My decision: it says what the product is, and "simulated" still tells a visitor it is not a real bank. This replaces the wording PLAN.md asked for.
- **Link preview and site icon.** Pasting the link into LinkedIn or Slack now shows a branded card, and the browser tab shows the beak mark. The card is drawn by Next.js at build time (`app/opengraph-image.tsx`), so there is no image file to keep in step with the design. **Trade-off:** it uses the default font, not the site's headline font, to avoid shipping a font file to the image renderer.

### Measuring the policy search with ranking metrics (29 Dec 2026)
- **What was missing.** The golden dataset measured hit rate and MRR with one correct section per question. That says "the answer was found" but not "how clean was the list" or "was the order right".
- **What I added.** Each question now also lists related sections, so relevance has grades: 2 = holds the answer, 1 = related. `evals/retrieval_eval.py` reports precision@1, precision@5, recall@5, MRR, MAP and nDCG@5. The formulas are in `backend/app/ranking_metrics.py` with tests worked out by hand.
- **It runs the search three ways**: meaning only, keywords only, and hybrid. That is an ablation: turn one part off and see what it was worth.
- **What it found.** Hybrid beats keywords-only on every measure. But meaning-only beat hybrid slightly on these 16 questions (nDCG 0.957 against 0.928). **I kept hybrid** because all 16 questions are full sentences, which suits meaning search, and 16 is too few to justify removing the guard for exact terms. I did not hide the result.
- **One change the numbers justified.** Two results often tie in reciprocal rank fusion. Ties are now broken by the meaning ranking, which moved hybrid MRR from 0.938 to 0.969. **Trade-off:** I tuned this on the same 16 questions I measure with, so the gain may be smaller on new questions.
- **Why precision@5 looks low (0.31).** A question has one to three relevant sections, so the best possible is 0.375. Always quote it next to that ceiling.
- **Say it:** "Hit rate told me the answer was found. I added graded labels so I could measure order and noise too, with nDCG and precision. The ablation showed vector search alone was slightly ahead on my set. I kept hybrid, said why, and the next step is exact-term questions to test that choice."

### Exact-term questions, and the bug they found (29 Dec 2026)
- **Why.** The first 16 search questions were all full sentences, which suits meaning search. People also type short exact terms ("paper statement fee", "60 days"). I added 16 of those to `evals/golden.json` under `policy_exact_terms`, with the relevant sections labelled before running anything. They are used only by the search evaluation, so the 39-case AI evaluation is unchanged.
- **The bug.** Keyword search returned nothing at all for "licensed financial adviser". Cause: the query was built by `plainto_tsquery` (which stems the words) and then passed through `to_tsquery` (which stemmed them again: 'licens' became 'licen'). The twice-stemmed words no longer matched the text. Fix: cast the text to `tsquery` instead, which keeps the stems as they are. Three tests in `backend/tests/test_policy_search.py` cover it without calling a model. The app never looked broken, because meaning search covered for it. Only the ablation showed it.
- **What the numbers say now** (nDCG@5). Full sentences: meaning 0.957, keywords 0.824, hybrid 0.928. Exact terms: meaning 0.950, keywords 0.963, hybrid 0.952. All 32: meaning 0.953, keywords 0.893, hybrid 0.940.
- **Chose: keep hybrid.** Each half wins on its own kind of question and hybrid is close to the best on both, so it is the safest single choice. **Trade-off, said plainly:** meaning-only still scores a little higher overall, by about one question in 32. With 42 sections the embedding model handles exact terms well. I did not re-tune the fusion to make hybrid come first, because tuning on the same 32 questions I measure with would only flatter the number.
- **Limits.** 32 questions, labelled by one person, over a small set of documents. One question moves a score by about 0.03.
- **Say it:** "I split my search evaluation into sentence questions and exact-term questions. Vectors won the first, keywords won the second, and hybrid was close to the best on both. The exact-term set also caught a double-stemming bug in my keyword query that vector search had been hiding."
