# PuffinBank data model

Ten tables in one Postgres database. Every table has a UUID primary key and a `created_at` timestamp.

## Diagram

```mermaid
erDiagram
    USERS ||--o{ ACCOUNTS : owns
    ACCOUNTS ||--o{ CARDS : has
    ACCOUNTS ||--o{ TRANSACTIONS : sends
    TRANSACTIONS ||--o| FRAUD_ALERTS : flags
    TRANSACTIONS ||--o{ DISPUTES : has
    USERS ||--o{ PENDING_APPROVALS : requests
    USERS ||--o{ AUDIT_LOG : acts
    USERS ||--o{ LLM_CALLS : makes

    USERS {
        uuid id PK
        string email UK
        string password_hash
        string full_name
        string role
    }
    ACCOUNTS {
        uuid id PK
        uuid user_id FK
        string account_number UK
        bigint balance_cents
        string status
    }
    CARDS {
        uuid id PK
        uuid account_id FK
        string last4
        string status
    }
    TRANSACTIONS {
        uuid id PK
        uuid from_account_id FK
        uuid to_account_id FK
        bigint amount_cents
        string status
        float fraud_score
        string idempotency_key UK
    }
    FRAUD_ALERTS {
        uuid id PK
        uuid transaction_id FK
        float score
        jsonb reasons
        string status
        uuid reviewed_by FK
    }
    DISPUTES {
        uuid id PK
        uuid transaction_id FK
        uuid opened_by FK
        string reason
        string status
    }
    PENDING_APPROVALS {
        uuid id PK
        uuid requested_for FK
        string action
        jsonb payload
        string status
        uuid decided_by FK
    }
    AUDIT_LOG {
        uuid id PK
        uuid actor_id FK
        string actor_role
        string action
        string target_type
        string target_id
        boolean via_agent
        jsonb detail
    }
    LLM_CALLS {
        uuid id PK
        uuid user_id FK
        string provider
        string model
        int input_tokens
        int output_tokens
        numeric cost_usd
        int latency_ms
    }
    POLICY_CHUNKS {
        uuid id PK
        string doc_title
        string section
        text content
        vector embedding
        tsvector search_text
    }
```

## Tables by group

| Group | Tables |
|---|---|
| Core banking | `users`, `accounts`, `cards`, `transactions` |
| Risk and control | `fraud_alerts`, `disputes`, `pending_approvals`, `audit_log` |
| AI support | `policy_chunks`, `llm_calls` |

## Allowed values

| Column | Values |
|---|---|
| `users.role` | customer, employee, admin |
| `accounts.status` | active, frozen |
| `cards.status` | active, frozen |
| `transactions.status` | pending, held, completed, rejected |
| `fraud_alerts.status` | open, approved, rejected |
| `disputes.status` | open, resolved |
| `pending_approvals.status` | pending, approved, rejected |

## Rules the database enforces

- `balance_cents` is never negative.
- `amount_cents` is always positive.
- `from_account_id` and `to_account_id` must differ.
- Role and status columns accept only the values listed above.
- `idempotency_key` is unique, so a repeated request cannot create a second transaction.
- `audit_log` is append-only: the application never updates or deletes its rows.

## Indexes

| Table | Index | Used by |
|---|---|---|
| `transactions` | Sender account and date | Transaction history |
| `fraud_alerts` | Status | Employee review queue |
| `pending_approvals` | Status | Employee approval queue |
| `audit_log` | Date | Admin audit view |
| `policy_chunks` | Vector index on `embedding` | Meaning-based search |
| `policy_chunks` | Text-search index on `search_text` | Keyword search |

## Design notes

| Choice | Reason |
|---|---|
| Whole cents in integers | Decimal fractions cause rounding errors with money |
| `fraud_score` on every transaction | All transfers are scored, which allows the model to be measured later |
| `reasons` as JSON | The explanation's shape varies by alert |
| `cards` separate from `accounts` | Freezing a card should not freeze the account |
| `payload` on pending approvals | The employee approves exactly what will run |
| `actor_role` copied into the audit log | Roles can change later, and the log must show what was true at the time |
| `embedding` and `search_text` side by side | One table serves both halves of hybrid search |

The vector column's dimension must match the embedding model in use. Double-entry bookkeeping is the next step for the ledger and is out of scope for this version.
