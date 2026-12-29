-- Tokens that were logged out before they expired. Checked on every request.
CREATE TABLE revoked_tokens (
    jti        TEXT PRIMARY KEY,
    expires_at TIMESTAMPTZ NOT NULL
);

-- One row per question to the public support chat, written before the model is called.
-- "visitor" is a keyed hash of the address, never the address itself.
CREATE TABLE support_chat_requests (
    id         BIGSERIAL PRIMARY KEY,
    visitor    TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX support_chat_requests_date_idx ON support_chat_requests (created_at);
