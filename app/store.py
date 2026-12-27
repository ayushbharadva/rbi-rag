"""Saved answers and the question log."""

import hashlib
import json
from dataclasses import asdict

from psycopg.types.json import Jsonb

from app.answer import SYSTEM, Result
from app.db import pool
from app.llm import current_model
from app.search import DEFAULT

KEEP_LOG_DAYS = 30


def key_for(question: str) -> str:
    """The same question gets a new key when anything that could change the answer has changed."""
    with pool().connection() as conn:
        rules = conn.execute("SELECT string_agg(content_hash, '' ORDER BY rbi_id) AS h FROM documents").fetchone()["h"]
    parts = [" ".join(question.lower().split()).rstrip("?!. "), current_model(), SYSTEM, repr(DEFAULT), rules or ""]
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()


def find_saved(question: str) -> Result | None:
    with pool().connection() as conn:
        row = conn.execute("SELECT result FROM saved_answers WHERE key = %s", (key_for(question),)).fetchone()
    return Result(**row["result"]) if row else None


def save(question: str, result: Result) -> None:
    if result.status not in ("answer", "ask", "not_found"):
        return  # a failed check may work next time
    with pool().connection() as conn:
        conn.execute("INSERT INTO saved_answers (key, result) VALUES (%s, %s) ON CONFLICT (key) DO NOTHING",
                     (key_for(question), Jsonb(json.loads(json.dumps(asdict(result), default=str)))))


def log(result: Result, cached: bool = False) -> str:
    with pool().connection() as conn:
        row = conn.execute(
            """INSERT INTO question_log (question, status, problems, chunks, model, tokens_in, tokens_out, ms, cached)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            (result.question, result.status, result.problems, [c["id"] for c in result.sources], result.model,
             result.tokens_in, result.tokens_out, Jsonb(result.ms), cached),
        ).fetchone()
    return str(row["id"])


def forget_old_questions() -> None:
    with pool().connection() as conn:
        conn.execute("DELETE FROM question_log WHERE asked_at < now() - make_interval(days => %s)", (KEEP_LOG_DAYS,))
