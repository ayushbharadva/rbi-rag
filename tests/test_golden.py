"""The test questions must be right before they can judge anything else."""

import json

import pytest

from app.config import ROOT
from evals.common import normal, questions
from tests.test_parse import PARSED


@pytest.mark.parametrize("q", questions(), ids=lambda q: q["id"])
def test_every_proof_is_really_in_the_rule(q):
    assert bool(q["evidence"]) == (q["type"] != "absent")
    for e in q["evidence"]:
        p = next(p for p in PARSED[e["rbi_id"]].paragraphs if p.number == e["para"])
        assert normal(e["quote"]) in normal(p.text)


def test_the_pages_did_not_change():
    assert len(json.loads((ROOT / "data" / "documents.json").read_text())) == 19
