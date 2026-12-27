"""Checks the web API with a pretend model. Needs the database."""

import json

import pytest
from fastapi.testclient import TestClient

from app import answer, main, store
from app.llm import ModelError, Reply, Usage

pytestmark = pytest.mark.db

CHUNK = {"id": 0, "rbi_id": 13141, "short": "KYC Directions", "applies_to": "Commercial Banks", "chapter": "", "heading": "",
         "paras": ["42"], "text": "at least once in every two years", "source_url": "https://www.rbi.org.in"}


@pytest.fixture
def client(monkeypatch):
    main.asked.clear()
    monkeypatch.setattr(store, "find_saved", lambda q: None)
    monkeypatch.setattr(store, "save", lambda q, r: None)
    monkeypatch.setattr(answer, "search", lambda q, cfg: [dict(CHUNK)])
    monkeypatch.setattr(answer, "stream", lambda *a, **k: Reply(iter("ANSWER\nEvery two years [1]."), Usage("pretend")))
    with TestClient(main.app) as c:
        yield c


def read(response) -> list[tuple[str, object]]:
    lines = [block.split("\n") for block in response.text.strip().split("\n\n")]
    return [(a.removeprefix("event: "), json.loads(b.removeprefix("data: "))) for a, b in lines]


def test_the_events_come_in_order(client):
    events = read(client.post("/api/ask", json={"question": "How often?"}))
    kinds = [k for k, _ in events]
    assert kinds[0] == "sources" and kinds[-1] == "done" and set(kinds[1:-1]) == {"token"}
    done = events[-1][1]
    assert done["status"] == "answer" and done["sources"][0]["cited"]
    assert client.post("/api/feedback", json={"id": done["id"], "helpful": True}).status_code == 204


def test_a_broken_model_does_not_look_like_no_answer(client, monkeypatch):
    def broken():
        raise ModelError("off")
        yield

    monkeypatch.setattr(answer, "stream", lambda *a, **k: Reply(broken()))
    kind, message = read(client.post("/api/ask", json={"question": "How often?"}))[-1]
    assert kind == "error" and "not available" in message


def test_limits(client):
    assert client.post("/api/ask", json={"question": "x" * 501}).status_code == 422
    codes = [client.post("/api/ask", json={"question": "How often?"}).status_code for _ in range(11)]
    assert codes == [200] * 10 + [429]


def test_a_place_is_given_back_after_every_question(client):
    """If a crash kept its place, the app would say "too many questions" for ever."""
    for _ in range(main.settings.max_parallel + 2):
        assert read(client.post("/api/ask", json={"question": "How often?"}))[-1][0] == "done"


def test_unknown_paragraph(client):
    assert client.get("/api/paragraph/999999999").status_code == 404


def test_visitors_behind_the_web_page_are_told_apart(monkeypatch):
    from starlette.requests import Request

    from app.config import settings
    from app.main import visitor

    def who(header):
        return visitor(Request({"type": "http", "client": ("10.0.0.2", 1), "headers": [(b"x-forwarded-for", header)]}))

    assert who(b"1.1.1.1") == "10.0.0.2"  # no proxy of ours: the header is not trusted
    monkeypatch.setattr(settings, "proxies", 1)
    assert who(b"1.1.1.1") == "1.1.1.1"
    assert who(b"9.9.9.9, 1.1.1.1") == "1.1.1.1"  # the visitor made up the first address
