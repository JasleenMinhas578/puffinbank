"""The keyword half of the policy search, on its own. No model is called: the vectors are made up."""
from app.services import policies

VECTOR = [1.0] + [0.0] * 767


def add(conn, title, section, content):
    conn.execute(
        "INSERT INTO policy_chunks (doc_title, section, content, embedding) VALUES (%s, %s, %s, %s::vector)",
        (title, section, content, str(VECTOR)),
    )


def keyword_search(conn, question):
    hits = policies.search_with(conn, question, VECTOR, by_meaning=False, by_words=True)
    return [h["section"] for h in hits]


def test_keyword_search_finds_words_whose_stem_changes_if_stemmed_twice(conn):
    # Found by the retrieval evaluation: "licensed financial adviser" matched nothing, because the query's
    # word stems were stemmed a second time ('licens' became 'licen') and no longer matched the text.
    add(conn, "Investing", "No personal advice", "For personal advice, speak to a licensed financial adviser.")
    add(conn, "Fees", "Paper statement fee", "A posted paper statement costs $2.00 per statement.")
    assert keyword_search(conn, "licensed financial adviser") == ["No personal advice"]


def test_keyword_search_matches_any_word_and_ranks_the_best_match_first(conn):
    add(conn, "Fees", "Paper statement fee", "A posted paper statement costs $2.00 per statement.")
    add(conn, "Fees", "Monthly account fee", "Everyday and Savings accounts have no monthly fee.")
    assert keyword_search(conn, "paper statement fee") == ["Paper statement fee", "Monthly account fee"]


def test_keyword_search_returns_nothing_when_no_word_matches(conn):
    add(conn, "Fees", "Paper statement fee", "A posted paper statement costs $2.00 per statement.")
    assert keyword_search(conn, "mortgage") == []
    assert keyword_search(conn, "the of") == []  # only common words, which full-text search ignores
