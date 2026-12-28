# PuffinBank architecture

One backend split into modules with clear boundaries (a modular monolith), one database, one frontend. This size suits a single developer. The fraud module is the first candidate to split out under load.

## Components

```mermaid
flowchart TD
    web[Web app, Next.js]
    subgraph backend[FastAPI backend]
        auth[Auth and role checks]
        banking[Banking service]
        fraud[Fraud scoring]
        chat[Chatbot service]
        agent[Agent service]
        audit[Audit log writer]
        gateway[Model gateway]
    end
    db[(Postgres with pgvector)]
    providers[Model providers]

    web --> auth
    auth --> banking
    auth --> chat
    auth --> agent
    banking --> fraud
    agent --> banking
    agent --> chat
    chat --> gateway
    agent --> gateway
    banking --> audit
    agent --> audit
    banking --> db
    chat --> db
    audit --> db
    gateway --> db
    gateway --> providers
```

| Component | Job |
|---|---|
| Web app | One set of pages per role |
| Auth and role checks | Verifies the login token, then checks role and ownership |
| Banking service | Accounts, cards, transfers, disputes |
| Fraud scoring | Scores a transfer before it commits |
| Chatbot service | Hybrid search over policy documents, cited answers |
| Agent service | Tool-calling loop that reuses banking and chatbot functions |
| Audit log writer | Appends a record for every state-changing action |
| Model gateway | Sends model calls to a primary provider, falls back to a second, logs cost |

## Transfer flow

```mermaid
flowchart TD
    start([Customer submits transfer]) --> validate{Valid amount and caller owns sender account?}
    validate -- No --> reject([Return error])
    validate -- Yes --> repeat{Request key already used?}
    repeat -- Yes --> original([Return original result])
    repeat -- No --> lock[Open database transaction and lock both accounts]
    lock --> funds{Balance covers amount?}
    funds -- No --> rollback([Roll back and return error])
    funds -- Yes --> score[Score with fraud model]
    score --> risky{Score above threshold?}
    risky -- Yes --> hold[Save as held and create fraud alert]
    risky -- No --> move[Debit sender, credit receiver, save as completed]
    hold --> log[Write audit record and commit]
    move --> log
    log --> done([Return result])
```

When an employee approves a held transfer, the lock, the balance check and the money movement run again, because the balance may have changed while the transfer waited.

## Agent action flow

```mermaid
sequenceDiagram
    actor Customer
    participant Agent
    participant Model as Model gateway
    participant Bank as Banking service
    participant DB as Postgres
    actor Employee

    Customer->>Agent: "Unfreeze my card"
    Agent->>Model: Message plus tool list
    Model-->>Agent: Call tool: request unfreeze
    Agent->>Bank: Request unfreeze, as this customer
    Bank->>Bank: Role and ownership checks
    Bank->>DB: Insert pending approval and audit record
    Bank-->>Agent: Awaiting review
    Agent-->>Customer: "Sent for review"
    Employee->>Bank: Approve
    Bank->>DB: Unfreeze card and write audit record
```

Safe tools (get balance, list transactions, search policies, freeze card, open dispute) skip the approval step and run immediately after the same checks.

## Key decisions

| Decision | Reason | Trade-off |
|---|---|---|
| Modular monolith | One thing to build, deploy and debug | Modules cannot scale independently |
| Agent tools reuse banking functions | Permissions are enforced in one place | Tools are limited to what the API allows |
| Agent has no database access | A manipulated prompt cannot read other customers' data | Less flexible queries |
| Fraud scored inline before commit | Fraud is blocked, not just detected later | Adds latency to each transfer |
| Money stored as whole cents | No rounding errors | Conversion needed for display |
| Unique request key per transfer | A retry cannot pay twice | One extra column and check |
| One Postgres for app data, vectors and logs | Simple to run and reason about | Vector search will not scale as far as a dedicated store |
| Gateway as a module | Fallback and cost logging with no extra deployment | Would be extracted if several apps shared it |
| scikit-learn and an embeddings API | Fits the 500 MB function limit | Depends on an outside embeddings service |

## Deployment

| Piece | Where |
|---|---|
| Frontend | Vercel project, root directory `frontend` |
| Backend | Vercel project, root directory `backend`, as Python functions |
| Database | Neon, pooled connection |
| Models | Free API tiers from two providers |
| Tests | GitHub Actions |
