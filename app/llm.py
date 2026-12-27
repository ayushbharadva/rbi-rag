"""Talks to the model that writes the answers. Ollama on the Mac, Groq for the public demo.

The rest of the app only knows stream(). Changing the provider is one setting.
"""

import json
from collections.abc import Iterator
from dataclasses import dataclass, field

import httpx
from openai import OpenAI, OpenAIError

from app.config import settings


class ModelError(RuntimeError):
    """The model is not available. This must never look like "the rules do not say"."""


@dataclass
class Usage:
    model: str = ""
    tokens_in: int = 0
    tokens_out: int = 0


@dataclass
class Reply:
    """Loop over it to get the text piece by piece. The usage is filled in at the end."""

    pieces: Iterator[str]
    usage: Usage = field(default_factory=Usage)

    def __iter__(self) -> Iterator[str]:
        return self.pieces

    def text(self) -> str:
        return "".join(self.pieces)


def _ollama(messages: list[dict], model: str, usage: Usage, limit: int) -> Iterator[str]:
    body = {
        "model": model, "messages": messages, "stream": True, "think": False, "keep_alive": "30m",
        "options": {"temperature": 0, "num_ctx": 8192, "num_predict": limit},
    }
    try:
        with httpx.stream("POST", f"{settings.ollama_url}/api/chat", json=body, timeout=httpx.Timeout(180, connect=3)) as r:
            if r.status_code != 200:
                raise ModelError(f"Ollama said {r.status_code}: {r.read().decode()[:200]}")
            for line in r.iter_lines():
                part = json.loads(line)
                if part.get("error"):
                    raise ModelError(part["error"])
                if text := part.get("message", {}).get("content"):
                    yield text
                if part.get("done"):
                    usage.tokens_in = part.get("prompt_eval_count", 0)
                    usage.tokens_out = part.get("eval_count", 0)
    except httpx.HTTPError as e:
        raise ModelError(f"Ollama did not answer. Is it running? ({type(e).__name__})") from e


def _groq(messages: list[dict], model: str, usage: Usage, limit: int) -> Iterator[str]:
    try:
        client = OpenAI(api_key=settings.groq_api_key, base_url="https://api.groq.com/openai/v1", timeout=60, max_retries=2)
        extra = {"reasoning_effort": "low"} if "gpt-oss" in model else {}
        for part in client.chat.completions.create(
            model=model, messages=messages, temperature=0, stream=True, max_completion_tokens=limit + 1000,
            stream_options={"include_usage": True}, **extra,
        ):
            if part.choices and (text := part.choices[0].delta.content):
                yield text
            if part.usage:
                usage.tokens_in, usage.tokens_out = part.usage.prompt_tokens, part.usage.completion_tokens
    except OpenAIError as e:
        raise ModelError(f"Groq did not answer ({type(e).__name__})") from e


def current_model() -> str:
    return settings.groq_model if settings.llm_provider == "groq" else settings.ollama_model


def stream(messages: list[dict], model: str | None = None, limit: int = 500) -> Reply:
    usage = Usage(model=model or current_model())
    provider = _groq if settings.llm_provider == "groq" else _ollama
    return Reply(provider(messages, usage.model, usage, limit), usage)
