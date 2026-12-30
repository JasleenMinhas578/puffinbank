"""Hybrid search over the policy documents.

Two searches run over the same table and their rankings are merged:
- vector similarity finds text that means the same thing ("blocked card" ~ "frozen card")
- full-text search finds exact words (fee names, "60 days")
Reciprocal rank fusion merges them: each result scores 1/(60 + its rank) in
each list, and the scores are added. It needs no tuning and no score scaling.
"""
import psycopg

from app.services import llm

_SEARCH_SQL = """
WITH by_meaning AS (
    SELECT id, row_number() OVER (ORDER BY embedding <=> %(vector)s::vector) AS rank
    FROM policy_chunks
    ORDER BY embedding <=> %(vector)s::vector
    LIMIT 10
),
words AS (
    -- Any of the question's words may match (OR), ranked by how well they match.
    -- The cast keeps the word stems as they are. Passing them through to_tsquery would stem them a second
    -- time ('licens' becomes 'licen') and the words would stop matching.
    SELECT replace(plainto_tsquery('english', %(question)s)::text, '&', '|')::tsquery AS query
),
by_words AS (
    SELECT p.id, row_number() OVER (ORDER BY ts_rank(p.search_text, w.query) DESC) AS rank
    FROM policy_chunks p, words w
    WHERE p.search_text @@ w.query
    ORDER BY ts_rank(p.search_text, w.query) DESC
    LIMIT 10
)
SELECT p.doc_title, p.section, p.content,
       COALESCE(1.0 / (60 + m.rank), 0) + COALESCE(1.0 / (60 + w.rank), 0) AS score
FROM policy_chunks p
LEFT JOIN by_meaning m ON m.id = p.id AND %(by_meaning)s
LEFT JOIN by_words w ON w.id = p.id AND %(by_words)s
WHERE m.id IS NOT NULL OR w.id IS NOT NULL
-- Two results often tie (first in one list, second in the other). The meaning ranking breaks the tie:
-- the retrieval evaluation showed it puts the answer first more often than the keyword ranking does.
ORDER BY score DESC, m.rank NULLS LAST, p.id
LIMIT %(limit)s
"""


def search(conn: psycopg.Connection, question: str, limit: int = 5) -> list[dict]:
    question = question.strip()[:500]
    if not question:
        return []
    return search_with(conn, question, llm.embed([question], for_query=True)[0], limit)


def search_with(conn: psycopg.Connection, question: str, vector: list[float], limit: int = 5,
                by_meaning: bool = True, by_words: bool = True) -> list[dict]:
    """The search itself. The app always uses both halves; the evaluation turns one off to measure what each adds."""
    return conn.execute(
        _SEARCH_SQL, {"vector": str(vector), "question": question, "limit": limit, "by_meaning": by_meaning, "by_words": by_words}
    ).fetchall()
