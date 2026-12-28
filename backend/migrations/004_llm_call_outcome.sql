-- Record failed model calls too, so the fallback rate is visible.
ALTER TABLE llm_calls ADD COLUMN ok BOOLEAN NOT NULL DEFAULT true;
ALTER TABLE llm_calls ADD COLUMN error TEXT;
