"""Apply the SQL files in backend/migrations, in name order, once each.

A table called schema_migrations remembers which files have run, so running
this again is safe and only applies new files.

    python scripts/migrate.py           # the main database (DATABASE_URL)
    python scripts/migrate.py --test    # the test database (TEST_DATABASE_URL)
"""
import os
import sys
from pathlib import Path

import psycopg
from dotenv import dotenv_values

BACKEND = Path(__file__).resolve().parents[1]
MIGRATIONS = BACKEND / "migrations"


def database_url(use_test: bool) -> str:
    name = "TEST_DATABASE_URL" if use_test else "DATABASE_URL"
    value = os.environ.get(name) or dotenv_values(BACKEND.parent / ".env").get(name)
    if not value:
        sys.exit(f"{name} is not set. Add it to .env.")
    return value


def migrate(url: str) -> list[str]:
    applied_now = []
    with psycopg.connect(url, autocommit=True, prepare_threshold=None) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            "name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
        )
        done = {row[0] for row in conn.execute("SELECT name FROM schema_migrations")}
        for path in sorted(MIGRATIONS.glob("*.sql")):
            if path.name in done:
                continue
            # Each file is all-or-nothing.
            with conn.transaction():
                conn.execute(path.read_text())
                conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (path.name,))
            applied_now.append(path.name)
    return applied_now


if __name__ == "__main__":
    use_test = "--test" in sys.argv
    names = migrate(database_url(use_test))
    target = "test database" if use_test else "main database"
    print(f"{target}: applied {names}" if names else f"{target}: already up to date")
