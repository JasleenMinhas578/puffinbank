-- Accounts come in two kinds. The database accepts only these values.
ALTER TABLE accounts
    ADD COLUMN account_type TEXT NOT NULL DEFAULT 'checking'
    CHECK (account_type IN ('checking', 'savings'));
