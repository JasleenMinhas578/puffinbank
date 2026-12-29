-- A short PIN a customer can use to verify from the public support chat.
-- Stored only as a bcrypt hash, like the password. NULL means no PIN is set.
ALTER TABLE users ADD COLUMN pin_hash TEXT;
