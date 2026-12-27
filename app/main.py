"""The web API.   uv run uvicorn app.main:app --reload"""

import json
import logging
import time
from collections import defaultdict, deque
from collections.abc import Iterator
from contextlib import asynccontextmanager
from threading import BoundedSemaphore, Lock
from typing import Literal
from uuid import UUID

import httpx
import psycopg
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app import store
from app.answer import Result, respond
from app.config import settings
from app.db import create_tables, pool
from app.embed import EmbeddingError
from app.llm import ModelError, current_model

logger = logging.getLogger("rbi-rag")


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        create_tables()
        store.forget_old_questions()
    except psycopg.Error as e:  # start anyway: /api/health says what is wrong
        logger.error("Database not ready: %s", e)
    yield


app = FastAPI(title="RBI Rulebook RAG", lifespan=lifespan)


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    history: list[Message] = Field(default=[], max_length=10)


class Feedback(BaseModel):
    id: UUID
    helpful: bool


# Protects the model from one busy visitor. It counts in memory, which is enough for one server.
asked: dict[str, deque] = defaultdict(deque)
lock = Lock()
working = BoundedSemaphore(settings.max_parallel)


def check_limit(visitor: str) -> None:
    now = time.monotonic()
    with lock:
        times = asked[visitor]
        while times and now - times[0] > 60:
            times.popleft()
        if len(times) >= settings.questions_per_minute:
            raise HTTPException(429, "That is a lot of questions. Please wait a minute.")
        times.append(now)


def visitor(request: Request) -> str:
    """Behind other servers, every request comes from the server in front. The real address is in a header.

    The front server of a public host adds the address at the END of that header. Everything before it was sent by
    the visitor and can be made up, so we count from the end. Without such a server we do not read the header at all.
    """
    chain = [a.strip() for a in request.headers.get("x-forwarded-for", "").split(",") if a.strip()]
    if settings.proxies and len(chain) >= settings.proxies:
        return chain[-settings.proxies]
    return request.client.host if request.client else "unknown"


def event(kind: str, data: object) -> str:
    return f"event: {kind}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


def show(chunk: dict) -> dict:
    """What the web page needs to know about a source."""
    keys = ("id", "short", "applies_to", "chapter", "heading", "paras", "text", "source_url")
    return {k: chunk[k] for k in keys} | {"cited": chunk.get("cited", False)}


def finish(result: Result, cached: bool) -> str:
    return event("done", {
        "id": store.log(result, cached), "status": result.status, "text": result.text, "question": result.question,
        "sources": [show(c) for c in result.sources], "ms": result.ms, "model": result.model, "cached": cached,
    })


def events(body: Question) -> Iterator[str]:
    if not working.acquire(blocking=False):
        yield event("error", "Too many questions at the same moment. Please try again in a few seconds.")
        return
    try:
        saved = None if body.history else store.find_saved(body.question)
        if saved:
            saved.ms = {"saved": 0}
            yield finish(saved, cached=True)
            return
        for kind, value in respond(body.question, [m.model_dump() for m in body.history]):
            if kind == "sources":
                yield event("sources", [show(c) for c in value])
            elif kind == "token":
                yield event("token", value)
            else:
                if not body.history:
                    store.save(body.question, value)
                yield finish(value, cached=False)
    except (ModelError, EmbeddingError) as e:
        logger.error("Model problem: %s", e)
        yield event("error", "The AI model is not available right now. This does not mean that the rules have no answer.")
    except psycopg.Error as e:
        logger.error("Database problem: %s", e)
        yield event("error", "The rule database is not available right now. Please try again in a minute.")
    finally:
        working.release()


@app.post("/api/ask")
def ask(body: Question, request: Request) -> StreamingResponse:
    check_limit(visitor(request))
    return StreamingResponse(events(body), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/paragraph/{chunk_id}")
def paragraph(chunk_id: int) -> dict:
    """The full paragraph around a chunk, so that people can read what comes before and after."""
    with pool().connection() as conn:
        rows = conn.execute(
            """SELECT c.id, c.text, c.chapter, c.heading, c.paras, d.title, d.applies_to, d.source_url
               FROM chunks me JOIN chunks c USING (rbi_id, style, embed_model) JOIN documents d USING (rbi_id)
               WHERE me.id = %s AND c.paras = me.paras ORDER BY c.ordinal""", (chunk_id,)).fetchall()
    if not rows:
        raise HTTPException(404, "This paragraph does not exist.")
    first = rows[0]
    return {k: first[k] for k in ("title", "applies_to", "chapter", "heading", "paras", "source_url")} | {
        "parts": [{"id": r["id"], "text": r["text"], "used": r["id"] == chunk_id} for r in rows]}


@app.post("/api/feedback", status_code=204)
def feedback(body: Feedback) -> None:
    with pool().connection() as conn:
        conn.execute("UPDATE question_log SET helpful = %s WHERE id = %s", (body.helpful, body.id))


@app.get("/api/health")
def health() -> dict:
    parts = {"database": "ok", "model": "ok"}
    try:
        with pool().connection() as conn:
            n = conn.execute("SELECT count(*) AS n FROM chunks WHERE style = %s AND embed_model = %s",
                             (settings.chunk_style, settings.embed_model)).fetchone()["n"]
        if not n:
            parts["database"] = "empty: run  python -m app.ingest"
    except psycopg.Error:
        parts["database"] = "not reachable"
    if settings.llm_provider == "ollama":
        try:
            names = [m["name"] for m in httpx.get(f"{settings.ollama_url}/api/tags", timeout=2).json()["models"]]
            if current_model() not in names:
                parts["model"] = f"missing: run  ollama pull {current_model()}"
        except httpx.HTTPError:
            parts["model"] = "Ollama is not running"
    elif not settings.groq_api_key:
        parts["model"] = "GROQ_API_KEY is not set"
    return {"ok": all(v == "ok" for v in parts.values()), "answers_with": current_model(), **parts}
