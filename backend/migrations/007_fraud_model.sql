-- A fraud model the admin can train from the bank's own reviewed transfers.
-- features:    what was known about a transfer at the moment it was scored. Training uses
--              exactly this, so the model never learns from anything that happened later.
-- fraud_label: true = confirmed fraud, false = confirmed genuine, NULL = nobody has said.
ALTER TABLE transactions ADD COLUMN features JSONB;
ALTER TABLE transactions ADD COLUMN fraud_label BOOLEAN;

CREATE TABLE fraud_models (
    id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    version    INTEGER NOT NULL UNIQUE,
    trained_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    trained_by UUID REFERENCES users (id),
    rows_used  INTEGER NOT NULL,
    fraud_rows INTEGER NOT NULL,
    -- The whole model is these numbers: one weight per input, plus how each input was scaled.
    -- Stored as plain JSON, so loading a model can never run code.
    weights    JSONB NOT NULL,
    metrics    JSONB NOT NULL,
    baseline   JSONB NOT NULL,
    active     BOOLEAN NOT NULL DEFAULT false
);
-- At most one model scores live transfers.
CREATE UNIQUE INDEX fraud_models_one_active ON fraud_models (active) WHERE active;
