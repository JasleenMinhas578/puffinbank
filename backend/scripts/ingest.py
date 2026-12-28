"""Load the policy documents into policy_chunks.

Each "## Section" of each Markdown file in /policies becomes one chunk. The
sections are short and self-contained, so splitting on headings keeps every
chunk about exactly one rule. Re-running replaces everything.

    python scripts/ingest.py
"""
import os
import sys
from pathlib import Path

import psycopg

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from scripts.migrate import database_url  # noqa: E402

os.environ.setdefault("DATABASE_URL", database_url(use_test=False))

from app.services import llm  # noqa: E402


def read_chunks() -> list[tuple[str, str, str]]:
    chunks = []
    for path in sorted((BACKEND.parent / "policies").glob("*.md")):
        title, section, lines = path.stem, None, []
        for line in path.read_text().splitlines() + ["## "]:
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("## "):
                if section and "".join(lines).strip():
                    chunks.append((title, section, " ".join(l.strip() for l in lines if l.strip())))
                section, lines = line[3:].strip(), []
            elif section:
                lines.append(line)
    return chunks


def ingest(url: str) -> int:
    chunks = read_chunks()
    vectors = llm.embed([f"{title}: {section}. {content}" for title, section, content in chunks], for_query=False)
    with psycopg.connect(url, prepare_threshold=None) as conn:
        conn.execute("TRUNCATE policy_chunks")
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO policy_chunks (doc_title, section, content, embedding) VALUES (%s, %s, %s, %s::vector)",
                [(t, s, c, str(v)) for (t, s, c), v in zip(chunks, vectors)],
            )
    return len(chunks)


if __name__ == "__main__":
    print(f"Ingested {ingest(database_url(use_test=False))} policy sections.")
