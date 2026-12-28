-- Policy text for the chatbot, stored twice over in one row:
--   embedding   : a list of 768 numbers placing the text by meaning (pgvector)
--   search_text : the words, prepared for Postgres full-text search
-- 768 matches gemini-embedding-001 when asked for 768 dimensions.
CREATE TABLE policy_chunks (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    doc_title   TEXT NOT NULL,
    section     TEXT NOT NULL,
    content     TEXT NOT NULL,
    embedding   vector(768) NOT NULL,
    search_text tsvector GENERATED ALWAYS AS (
        to_tsvector('english', doc_title || ' ' || section || ' ' || content)
    ) STORED,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (doc_title, section)
);
-- HNSW: a graph index that finds the nearest vectors without comparing every row.
CREATE INDEX policy_chunks_embedding_idx ON policy_chunks USING hnsw (embedding vector_cosine_ops);
-- GIN: the standard index for full-text search.
CREATE INDEX policy_chunks_search_idx ON policy_chunks USING gin (search_text);
