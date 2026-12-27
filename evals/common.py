"""Shared by all evaluation scripts."""

import json
import re

from app.config import ROOT


def questions(split: str = "all") -> list[dict]:
    rows = [json.loads(x) for x in (ROOT / "evals" / "golden.jsonl").read_text().splitlines()]
    return [r for r in rows if split in ("all", r["split"])]


def normal(text: str) -> str:
    """Ignore line breaks, spaces and capital letters when looking for a quote."""
    return re.sub(r"\s+", "", text).lower()


def proves(chunk: dict, evidence: dict) -> bool:
    """A chunk counts as found only if it is from the right rule AND contains the exact proof."""
    return chunk["rbi_id"] == evidence["rbi_id"] and normal(evidence["quote"]) in normal(chunk["text"])
