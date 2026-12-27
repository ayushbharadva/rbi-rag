"""Finds the chunks that are most likely to answer a question."""

from dataclasses import dataclass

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


def by_meaning(question: str, cfg: SearchConfig, limit: int) -> list[dict]:
    """Compares the question with every chunk. With a few thousand chunks this takes milliseconds."""
    vector = np.array(embed_question(question, cfg.embed_model), dtype=np.float32)
    with pool().connection() as conn:
        return conn.execute(
            f"""SELECT {COLUMNS}, 1 - (c.embedding <=> %s) AS score
                FROM chunks c JOIN documents d USING (rbi_id)
                WHERE c.style = %s AND c.embed_model = %s
                ORDER BY c.embedding <=> %s LIMIT %s""",
            (vector, cfg.style, cfg.embed_model, vector, limit),
        ).fetchall()


def search(question: str, cfg: SearchConfig = SearchConfig()) -> list[dict]:
    return by_meaning(question, cfg, cfg.top)
