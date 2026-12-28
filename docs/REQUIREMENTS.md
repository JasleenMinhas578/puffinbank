# PuffinBank requirements

PuffinBank is a fictional online bank built as a portfolio project. All customers, accounts and money are synthetic.

## Purpose

Show that AI can do real work inside a bank safely:

- A fraud model checks every transfer before money moves.
- A chatbot answers policy questions and cites its sources.
- An agent acts for customers using only their permissions, with human approval for risky actions and a full audit trail.

## Roles

| Role | Who they are |
|---|---|
| Customer | Holds accounts and cards, moves money, asks questions |
| Employee | Reviews flagged transfers and agent requests |
| Admin | Oversees activity through the audit log |

## Functional requirements

### Customer

| ID | Requirement |
|---|---|
| FR-1 | A customer can log in with email and password. |
| FR-2 | A customer can see only their own accounts, balances and transaction history. |
| FR-3 | A customer can send money from their own account to another account. |
| FR-4 | A customer can ask the chatbot policy questions and see the source of each answer. |
| FR-5 | A customer can ask the agent to check a balance, list transactions, freeze a card or open a dispute. |
| FR-6 | A customer can ask the agent to unfreeze a card. The request waits for employee approval. |

### Employee

| ID | Requirement |
|---|---|
| FR-7 | An employee can see the queue of transfers held by the fraud model, with the risk score and reasons. |
| FR-8 | An employee can approve or reject a held transfer. |
| FR-9 | An employee can see and decide on actions the agent has requested. |
| FR-10 | An employee can freeze or unfreeze a card. |

### Admin

| ID | Requirement |
|---|---|
| FR-11 | An admin can view the audit log: who did what, when, and whether it came through the agent. |

### System

| ID | Requirement |
|---|---|
| FR-12 | Every transfer is scored by the fraud model before any money moves. |
| FR-13 | A transfer scoring above the threshold is held and creates a fraud alert. |
| FR-14 | Every state-changing action writes an audit record. |
| FR-15 | Every model call is logged with provider, tokens, latency and estimated cost. |
| FR-16 | If the primary model provider fails, the call falls back to a second provider. |

## Non-functional requirements

| ID | Area | Requirement |
|---|---|---|
| NFR-1 | Correctness | A transfer completes fully or not at all. Balances never go negative. |
| NFR-2 | Correctness | A repeated request with the same request key never moves money twice. |
| NFR-3 | Security | Every request passes a role check and an ownership check in the backend. |
| NFR-4 | Security | The agent has only the permissions of the customer it acts for and no direct database access. |
| NFR-5 | Security | Text from chat messages and documents never changes the agent's permissions or instructions. |
| NFR-6 | Security | Passwords are stored hashed. Secrets live in environment variables, never in the repository. |
| NFR-7 | Auditability | Audit records are append-only. |
| NFR-8 | Groundedness | The chatbot answers only from policy documents and says so when the answer is not there. |
| NFR-9 | Cost | The whole system runs on free tiers. |
| NFR-10 | Deployment | The backend bundle stays under Vercel's 500 MB Python function limit. |
| NFR-11 | Usability | Pages have real loading, empty and error states, work by keyboard and hold up on a phone. |

## Out of scope

- Real payments or real customer data
- Multiple agents
- Streaming pipelines, Kubernetes
- A churn model
- User-management and cost-dashboard screens
- Double-entry bookkeeping (noted as the next step for the ledger)

## Success measures

| Measure | How it is measured |
|---|---|
| Fraud model quality | Precision, recall and PR-AUC on held-out data |
| Chatbot quality | Accuracy and citation correctness on 20 written questions |
| Agent quality | Success rate on 15 tasks, including refusals and one approval case |
| Cost | Average tokens and estimated cost per chat |
