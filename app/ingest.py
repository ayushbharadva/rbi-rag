"""Reads the saved RBI pages and stores their chunks. Run it again any time: it only does new work.

    uv run python -m app.ingest                          the index from the settings
    uv run python -m app.ingest para_label bge-small     another chunk style and embedding model
"""

import hashlib
import json
import sys
import time

import numpy as np

from app.chunk import cut
from app.config import ROOT, settings
from app.db import create_tables, pool
from app.embed import embed
from app.parse import Document, parse

SOURCE = "https://www.rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id={}"


def load(rbi_id: int) -> tuple[Document, str]:
    html = (ROOT / "data" / "raw" / f"{rbi_id}.html").read_text(encoding="utf-8", errors="ignore")
    doc = parse(html)
    return doc, hashlib.sha256("\n".join(p.text for p in doc.paragraphs).encode()).hexdigest()


def manifest() -> list[dict]:
    return json.loads((ROOT / "data" / "documents.json").read_text())


def ingest_one(info: dict, style: str, model: str) -> dict:
    doc, content_hash = load(info["rbi_id"])
    chunks = cut(doc, style, info["short"], info["applies_to"])
    with pool().connection() as conn:  # one transaction: a crash leaves the old version in place
        conn.execute(
            """INSERT INTO documents (rbi_id, title, short, topic, institution, applies_to, issued_on, source_url, content_hash)
               VALUES (%(rbi_id)s, %(title)s, %(short)s, %(topic)s, %(institution)s, %(applies_to)s, %(issued)s, %(url)s, %(hash)s)
               ON CONFLICT (rbi_id) DO UPDATE SET title = excluded.title, short = excluded.short, topic = excluded.topic,
                 institution = excluded.institution, applies_to = excluded.applies_to, issued_on = excluded.issued_on,
                 content_hash = excluded.content_hash, ingested_at = now()""",
            info | {"title": doc.title, "issued": doc.issued_on, "hash": content_hash, "url": SOURCE.format(info["rbi_id"])},
        )
        old = conn.execute(
            "SELECT hash, embedding FROM chunks WHERE rbi_id = %s AND style = %s AND embed_model = %s",
            (info["rbi_id"], style, model),
        ).fetchall()
        known = {r["hash"]: r["embedding"] for r in old}
        new = list({c.hash: c for c in chunks if c.hash not in known}.values())
        if not new and len(old) == len(chunks):
            return {"chunks": len(chunks), "embedded": 0}
        for c, v in zip(new, embed([c.search_text for c in new], model) if new else []):
            known[c.hash] = np.array(v, dtype=np.float32)
        conn.execute("DELETE FROM chunks WHERE rbi_id = %s AND style = %s AND embed_model = %s", (info["rbi_id"], style, model))
        with conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO chunks (rbi_id, style, embed_model, ordinal, chapter, heading, paras, text, search_text, hash, embedding)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                [(info["rbi_id"], style, model, c.ordinal, c.chapter, c.heading, c.paras, c.text, c.search_text, c.hash, known[c.hash])
                 for c in chunks],
            )
    return {"chunks": len(chunks), "embedded": len(new)}


def main(style: str, model: str) -> None:
    create_tables()
    began, total, fresh = time.perf_counter(), 0, 0
    for info in manifest():
        r = ingest_one(info, style, model)
        total, fresh = total + r["chunks"], fresh + r["embedded"]
        print(f"{info['rbi_id']}  {r['chunks']:4} chunks  {r['embedded']:4} new  {info['short']} / {info['applies_to']}")
    print(f"{style} + {model}: {total} chunks, {fresh} newly embedded, {time.perf_counter() - began:.1f}s")


if __name__ == "__main__":
    args = sys.argv[1:]
    main(args[0] if args else settings.chunk_style, args[1] if len(args) > 1 else settings.embed_model)
