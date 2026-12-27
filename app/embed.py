"""Turns text into embeddings: lists of numbers where similar meaning gives similar numbers."""

import hashlib
from functools import lru_cache

import httpx
import numpy as np

from app.config import ROOT, settings

# Questions and documents are different kinds of text, so these models want a hint on the question.
QUESTION_HINT = {
    "qwen3-embedding": "Instruct: Given a question about banking rules, retrieve the paragraph that answers it\nQuery: ",
    "bge-small": "Represent this sentence for searching relevant passages: ",
}
SMALL = {"bge-small": "BAAI/bge-small-en-v1.5"}  # runs inside our own program, without Ollama


class EmbeddingError(RuntimeError):
    pass


@lru_cache
def _small(name: str):
    from fastembed import TextEmbedding

    return TextEmbedding(SMALL[name], cache_dir=str(ROOT / ".models"))


SAVED = ROOT / "data" / "embeddings.npz"


def key(text: str, model: str) -> str:
    return hashlib.sha256(f"{model}\n{text}".encode()).hexdigest()[:24]


@lru_cache
def _saved() -> dict[str, np.ndarray]:
    """Embeddings kept in the repo. With them a new computer, or GitHub, needs no model to build the index."""
    if not SAVED.exists():
        return {}
    with np.load(SAVED) as f:
        return dict(zip(f["keys"].tolist(), f["vectors"].astype(np.float32)))


def embed(texts: list[str], model: str | None = None) -> list[list[float]]:
    model = model or settings.embed_model
    saved = {t: _saved().get(key(t, model)) for t in texts}
    missing = [t for t in saved if saved[t] is None]
    fresh = dict(zip(missing, _ask_model(missing, model))) if missing else {}
    return [fresh[t] if t in fresh else saved[t].tolist() for t in texts]


def _ask_model(texts: list[str], model: str) -> list[list[float]]:
    if model in SMALL:
        return [v.tolist() for v in _small(model).embed(texts, batch_size=16)]
    vectors = []
    for i in range(0, len(texts), 32):
        try:
            r = httpx.post(f"{settings.ollama_url}/api/embed", timeout=120,
                           json={"model": model, "input": texts[i : i + 32], "keep_alive": "30m"})
            r.raise_for_status()
        except httpx.HTTPError as e:
            raise EmbeddingError(f"The embedding model {model} did not answer: {e}") from e
        vectors += r.json()["embeddings"]
    return vectors


def question_text(question: str, model: str) -> str:
    return QUESTION_HINT.get(model.split(":")[0], "") + question


@lru_cache(maxsize=2000)
def embed_question(question: str, model: str | None = None) -> list[float]:
    model = model or settings.embed_model
    return embed([question_text(question, model)], model)[0]
