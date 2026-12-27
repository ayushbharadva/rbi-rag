"""Finds the chunks that are most likely to answer a question.

question -> who is it about? -> leave out lookalike rules -> search by meaning -> best chunks

Search by words is here too, but off: it did not help (docs/phase-4-better-search.md).
"""

import re
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from app.config import settings
from app.db import pool
from app.embed import embed_question

COLUMNS = """c.id, c.rbi_id, c.chapter, c.heading, c.paras, c.text, c.search_text,
             d.short, d.applies_to, d.institution, d.topic, d.source_url"""


@dataclass(frozen=True)
class SearchConfig:
    style: str = settings.chunk_style
    embed_model: str = settings.embed_model
    top: int = 5  # how many chunks the model gets to read
    words: str = ""  # also search by words: "postgres" (its own ranking) or "bm25"
    words_weight: float = 1.0  # how much the word search counts in the merge
    twins: bool = True  # leave out rules that are written for another institution
    pool: int = 20  # how many chunks each search may suggest before the merge


# Order matters: "payments bank" must be found before "bank".
INSTITUTIONS = [
    ("nbfc", r"\bnbfcs?\b|non[- ]banking financial"),
    ("payments_bank", r"\bpayments? banks?\b"),
    ("small_finance_bank", r"\bsmall finance banks?\b|\bsfbs?\b"),
    ("payment_aggregator", r"\bpayment aggregators?\b|\bpa-cb\b"),
    ("payment_operator", r"\bpayment system operators?\b|\bpsos?\b"),
    ("ppi_issuer", r"\bwallets?\b|\bprepaid\b|\bppis?\b"),
    ("commercial_bank", r"\bcommercial banks?\b"),
]


def institutions_in(question: str) -> set[str]:
    found, rest = set(), question.lower()
    for name, pattern in INSTITUTIONS:
        rest, n = re.subn(pattern, " ", rest)
        if n:
            found.add(name)
    return found


@lru_cache
def rules() -> list[dict]:
    with pool().connection() as conn:
        return conn.execute("SELECT rbi_id, topic, institution FROM documents").fetchall()


def twins_to_skip(named: set[str]) -> list[int]:
    """If the user says "NBFC", skip the KYC rules of banks, but only because an NBFC version exists.

    A rule without a version for this institution stays in: it may still hold the answer.
    """
    covered = {r["topic"] for r in rules() if r["institution"] in named}
    return [r["rbi_id"] for r in rules() if r["topic"] in covered and r["institution"] not in named]


DEFAULT = SearchConfig()


def by_meaning(question: str, cfg: SearchConfig, limit: int, skip: list[int]) -> list[dict]:
    """Compares the question with every chunk. With a few thousand chunks this takes milliseconds."""
    vector = np.array(embed_question(question, cfg.embed_model), dtype=np.float32)
    with pool().connection() as conn:
        return conn.execute(
            f"""SELECT {COLUMNS}, 1 - (c.embedding <=> %s) AS score
                FROM chunks c JOIN documents d USING (rbi_id)
                WHERE c.style = %s AND c.embed_model = %s AND NOT c.rbi_id = ANY(%s)
                ORDER BY c.embedding <=> %s LIMIT %s""",
            (vector, cfg.style, cfg.embed_model, skip, vector, limit),
        ).fetchall()


def by_words(question: str, cfg: SearchConfig, limit: int, skip: list[int]) -> list[dict]:
    """Finds chunks that share words with the question. Any word may match; more and closer is better."""
    with pool().connection() as conn:
        return conn.execute(
            f"""WITH q AS (SELECT replace(plainto_tsquery('english', %s)::text, '&', '|')::tsquery AS query)
                SELECT {COLUMNS}, ts_rank_cd(c.words, q.query, 1) AS score
                FROM q, chunks c JOIN documents d USING (rbi_id)
                WHERE c.style = %s AND c.embed_model = %s AND NOT c.rbi_id = ANY(%s) AND c.words @@ q.query
                ORDER BY score DESC, c.id LIMIT %s""",
            (question, cfg.style, cfg.embed_model, skip, limit),
        ).fetchall()


def by_bm25(question: str, cfg: SearchConfig, limit: int, skip: list[int]) -> list[dict]:
    """BM25 written in SQL. Unlike Postgres' own ranking, a rare word counts more than a common one."""
    with pool().connection() as conn:
        return conn.execute(
            f"""WITH hits AS (
                    SELECT c.id, w.lexeme, cardinality(w.positions) AS tf, length(c.search_text)::float AS len
                    FROM chunks c, unnest(c.words) w
                    WHERE c.style = %(style)s AND c.embed_model = %(model)s
                      AND c.words @@ replace(plainto_tsquery('english', %(q)s)::text, '&', '|')::tsquery
                      AND w.lexeme = ANY(tsvector_to_array(to_tsvector('english', %(q)s)))),
                size AS (SELECT count(*)::float AS n, avg(length(search_text)) AS avg_len
                         FROM chunks WHERE style = %(style)s AND embed_model = %(model)s),
                rarity AS (SELECT lexeme, ln(1 + (n - count(*) + 0.5) / (count(*) + 0.5)) AS idf
                           FROM hits, size GROUP BY lexeme, n),
                best AS (SELECT id, sum(idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * len / avg_len))) AS score
                         FROM hits JOIN rarity USING (lexeme), size GROUP BY id)
                SELECT {COLUMNS}, best.score FROM best JOIN chunks c USING (id) JOIN documents d USING (rbi_id)
                WHERE NOT c.rbi_id = ANY(%(skip)s) ORDER BY best.score DESC, c.id LIMIT %(limit)s""",
            {"q": question, "style": cfg.style, "model": cfg.embed_model, "skip": skip, "limit": limit},
        ).fetchall()


def merge(*lists: list[dict], weights: tuple[float, ...] = (1, 1)) -> list[dict]:
    """Reciprocal rank fusion. The two scores cannot be compared, but the positions can."""
    points: dict[int, float] = {}
    chunks: dict[int, dict] = {}
    for found, weight in zip(lists, weights):
        for rank, chunk in enumerate(found, 1):
            points[chunk["id"]] = points.get(chunk["id"], 0) + weight / (60 + rank)
            chunks[chunk["id"]] = chunk
    return [chunks[i] for i in sorted(points, key=points.get, reverse=True)]


def search(question: str, cfg: SearchConfig = DEFAULT) -> list[dict]:
    skip = twins_to_skip(institutions_in(question)) if cfg.twins else []
    found = by_meaning(question, cfg, cfg.pool, skip)
    if cfg.words:
        find = by_bm25 if cfg.words == "bm25" else by_words
        found = merge(found, find(question, cfg, cfg.pool, skip), weights=(1, cfg.words_weight))
    return found[: cfg.top]
