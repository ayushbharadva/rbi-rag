"""Checks the answer path with a pretend model and pretend search. Fast, free, always the same."""

import pytest

from app import answer
from app.check import numbers, problems
from app.llm import ModelError, Reply, Usage
from app.search import institutions_in, merge

SOURCE = {"id": 1, "rbi_id": 13141, "short": "KYC Directions", "applies_to": "Commercial Banks", "paras": ["42"],
          "text": "at least once in every two years for high-risk customers"}


@pytest.fixture
def model_says(monkeypatch):
    def setup(text):
        monkeypatch.setattr(answer, "search", lambda q, cfg: [dict(SOURCE)])
        monkeypatch.setattr(answer, "stream", lambda messages, model=None, limit=0: Reply(iter(text), Usage("pretend")))
    return setup


def test_a_good_answer_passes(model_says):
    model_says("ANSWER\nCommercial banks must do it every 2 years [1].")
    r = answer.ask("How often?")
    assert (r.status, r.text) == ("answer", "Commercial banks must do it every 2 years [1].")
    assert r.sources[0]["cited"]


@pytest.mark.parametrize("text", [
    "ANSWER\nEvery two years.",  # no citation
    "ANSWER\nEvery two years [7].",  # a source that does not exist
    "ANSWER\nEvery three years [1].",  # a number that is not in the source
    "Every two years [1].",  # not the format we asked for
    "Ask your bank, it is every two years [1].",  # looks like ASK, but the model chose nothing
])
def test_a_bad_answer_is_never_shown_as_an_answer(model_says, text):
    model_says(text)
    r = answer.ask("How often?")
    assert r.status == "failed_check" and r.text == answer.FAILED_CHECK and r.problems


def test_refusing_and_asking(model_says):
    model_says("NOT_FOUND")
    assert answer.ask("Repo rate?").status == "not_found"
    model_says("ASK\nDo you mean a bank or an NBFC?")
    assert answer.ask("How much?").text == "Do you mean a bank or an NBFC?"


# The second one is what the real Qwen 3.5 writes. The pretend model never did, so 3 of its first 4 answers were lost.
@pytest.mark.parametrize("start", ["ANSWER\n", "ANSWER - ", "**ANSWER:** ", "ANSWER — "])
def test_the_status_word_is_understood_and_never_streamed(model_says, start):
    model_says(start + "Every two years [1].")
    assert answer.ask("How often?").status == "answer"
    shown = "".join(v for k, v in answer.respond("How often?") if k == "token")
    assert shown == "Every two years [1]."


def test_a_stopped_model_is_an_error_not_a_refusal(model_says, monkeypatch):
    model_says("")

    def broken():
        raise ModelError("off")
        yield

    monkeypatch.setattr(answer, "stream", lambda *a, **k: Reply(broken()))
    with pytest.raises(ModelError):
        answer.ask("How often?")


def test_numbers_are_compared_by_value():
    assert numbers("₹1,00,000/-") == numbers("1 lakh") == {"100000"}
    assert numbers("₹1 crore") == {"10000000"}
    assert numbers("two years [3]") == {"2"}
    assert problems("Up to ₹80,000 is fine [1].", ["up to ₹1,00,000"], "Can I pay ₹80,000?") == []


def test_the_institution_is_recognised():
    assert institutions_in("Can a payments bank or an NBFC do this?") == {"payments_bank", "nbfc"}
    assert institutions_in("Does a non-banking financial company need it?") == {"nbfc"}
    assert institutions_in("What is KYC?") == set()


def test_a_chunk_found_by_both_searches_comes_first():
    a, b, c = {"id": 1}, {"id": 2}, {"id": 3}
    assert merge([a, b], [c, b])[0] == b
