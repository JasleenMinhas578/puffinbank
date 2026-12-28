-- Investing: made-up funds, what each customer holds, and every order placed.
-- Units have four decimals so a customer can invest any dollar amount.
CREATE TABLE funds (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ticker      TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    kind        TEXT NOT NULL,
    risk_level  INTEGER NOT NULL CHECK (risk_level BETWEEN 1 AND 5),
    fee_percent NUMERIC(5, 2) NOT NULL CHECK (fee_percent >= 0),
    price_cents BIGINT NOT NULL CHECK (price_cents > 0),
    summary     TEXT NOT NULL
);

CREATE TABLE holdings (
    user_id UUID NOT NULL REFERENCES users (id),
    fund_id UUID NOT NULL REFERENCES funds (id),
    units   NUMERIC(18, 4) NOT NULL CHECK (units >= 0),
    PRIMARY KEY (user_id, fund_id)
);

CREATE TABLE investment_orders (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users (id),
    account_id      UUID NOT NULL REFERENCES accounts (id),
    fund_id         UUID NOT NULL REFERENCES funds (id),
    side            TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    amount_cents    BIGINT NOT NULL CHECK (amount_cents > 0),
    units           NUMERIC(18, 4) NOT NULL CHECK (units > 0),
    price_cents     BIGINT NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX investment_orders_user_idx ON investment_orders (user_id, created_at DESC);
