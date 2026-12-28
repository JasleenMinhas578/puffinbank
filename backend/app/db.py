"""Database access: one short-lived connection per request.

Serverless functions start and stop constantly, so we do not keep our own
pool. Neon's pooled connection string puts a pooler (PgBouncer) in front of
Postgres that hands out connections cheaply instead.

Connections are in autocommit mode. Any code that writes opens an explicit
`with conn.transaction():` block, so it is always visible in the service code
where a transaction begins, commits and rolls back.
"""
from collections.abc import Iterator

import psycopg
from psycopg.rows import dict_row

from app.config import get_settings


def connect() -> psycopg.Connection:
    return psycopg.connect(
        get_settings().database_url,
        autocommit=True,
        row_factory=dict_row,
        # Neon's pooler shares server connections between clients, so
        # server-side prepared statements must be switched off.
        prepare_threshold=None,
    )


def get_conn() -> Iterator[psycopg.Connection]:
    """FastAPI dependency: open a connection, close it when the request ends."""
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()
