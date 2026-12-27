"""The connection to Postgres."""

import atexit
from functools import lru_cache

from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import ROOT, settings


def _prepare(conn):
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    conn.commit()
    register_vector(conn)


@lru_cache
def pool() -> ConnectionPool:
    p = ConnectionPool(
        settings.database_url,
        min_size=1,
        max_size=8,
        timeout=5,  # a stopped database must give an error quickly, not hang
        configure=_prepare,
        kwargs={"row_factory": dict_row},
        open=True,
    )
    atexit.register(p.close)  # otherwise every command line run waits 10 seconds at the end
    return p


def create_tables() -> None:
    with pool().connection() as conn:
        conn.execute((ROOT / "app" / "schema.sql").read_text())
