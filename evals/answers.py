"""Scores whole answers. Slow, because a real model writes them, so every answer is saved and never asked twice.

    uv run python -m evals.answers run   qwen3.5:9b            let a model answer the dev questions
    uv run python -m evals.answers judge qwen3.5:9b gemma4:12b let the other model judge those answers
    uv run python -m evals.answers table                       show all scores
    uv run python -m evals.answers test-judge gemma4:12b       can this judge tell right from wrong?

Add --held for the questions that were kept back.
"""

import json
import re
import statistics
import sys
from pathlib import Path

from app import embed
from app.answer import ask, source_text
from app.check import citations
from app.config import ROOT
from app.llm import stream
from evals.common import proves, questions

RESULTS = ROOT / "evals" / "results"
EXPECTED = {"direct": "answer", "lookalike": "answer", "unclear": "ask", "absent": "not_found"}

JUDGE = """You check answers about RBI rules. You get a question, the correct answer, and a student's answer.
Reply CORRECT if the student's answer gives the same facts as the correct answer. Extra true detail and other wording are fine.
Reply WRONG if a number, amount, time limit, condition or institution is different, or if the main point is missing.
Reply with one word."""


def file_for(model: str, split: str) -> Path:
    RESULTS.mkdir(exist_ok=True)
    return RESULTS / f"answers-{re.sub(r'[^a-z0-9.]+', '-', model)}-{split}.json"


def read(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def write(path: Path, rows: dict) -> None:
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")


def seconds(ms: dict[str, int]) -> float:
    """The whole waiting time. "write" starts after the search, so it already contains "first_word"."""
    return sum(v for step, v in ms.items() if step != "first_word") / 1000


def run(model: str, split: str) -> None:
    path = file_for(model, split)
    rows = read(path)
    embed._saved = dict  # the questions have saved embeddings; real users do not, so the time must include them
    ask("warm up", model=model)  # loading the model must not count as answering time
    for q in questions(split):
        if q["id"] in rows:
            continue
        r = ask(q["question"], model=model)
        cited = [r.sources[n - 1] for n in citations(r.text)] if r.status == "answer" else []
        rows[q["id"]] = {
            "status": r.status, "text": r.text, "problems": r.problems, "ms": r.ms, "tokens_in": r.tokens_in, "tokens_out": r.tokens_out,
            "found": any(proves(c, e) for c in r.sources for e in q["evidence"]),
            "cited_right": any(proves(c, e) for c in cited for e in q["evidence"]),
            "cited_text": [source_text(c) for c in cited],
        }
        write(path, rows)
        print(f"{q['id']:13} {r.status:12} {seconds(r.ms):5.1f}s  {r.text[:110]!r}", flush=True)


def verdict(question: str, right: str, answer: str, by: str) -> bool:
    answer = re.sub(r"\s*\[[\d, ]+\]", "", answer)  # citations are scored by code, not by the judge
    text = f"Question: {question}\nCorrect answer: {right}\nStudent's answer: {answer}"
    reply = stream([{"role": "system", "content": JUDGE}, {"role": "user", "content": text}], by, limit=10).text().strip().upper()
    if not reply.startswith(("CORRECT", "WRONG")):
        raise ValueError(f"The judge {by} did not follow its instructions: {reply!r}")
    return reply.startswith("CORRECT")


def with_wrong_number(text: str) -> str | None:
    """The same answer with one number changed, or None if it has no number."""
    words = {"one": "four", "two": "five", "three": "seven", "five": "two", "six": "nine", "seven": "three", "ten": "forty"}
    found = re.search(r"\d+|\b(" + "|".join(words) + r")\b", text, re.IGNORECASE)
    if not found:
        return None
    old = found.group()
    new = str(int(old) * 3 + 1) if old.isdigit() else words[old.lower()]
    return text[: found.start()] + new + text[found.end():]


def test_judge(by: str) -> None:
    """Right answers must pass, and the same answers with one wrong number must fail."""
    accepted, caught, missed = [], [], []
    for q in questions("dev"):
        wrong = with_wrong_number(q["answer"]) if EXPECTED[q["type"]] == "answer" else None
        if not wrong:
            continue
        accepted.append(verdict(q["question"], q["answer"], q["answer"], by))
        caught.append(not verdict(q["question"], q["answer"], wrong, by))
        if not caught[-1]:
            missed.append(f"  missed: {wrong!r} instead of {q['answer']!r}")
    print(f"{by}: accepted {sum(accepted)} of {len(accepted)} right answers, caught {sum(caught)} of {len(caught)} wrong numbers")
    print("\n".join(missed))


def judge(model: str, by: str, split: str) -> None:
    path = file_for(model, split)
    rows = read(path)
    for q in questions(split):
        row = rows.get(q["id"])
        if not row or row["status"] != "answer" or EXPECTED[q["type"]] != "answer" or row.get("judge", {}).get("by") == by:
            continue
        row["judge"] = {"by": by, "correct": verdict(q["question"], q["answer"], row["text"], by)}
        write(path, rows)
        if not row["judge"]["correct"]:
            print(f"WRONG {q['id']}: {row['text'][:200]!r}\n      expected: {q['answer']!r}", flush=True)


def score(model: str, split: str) -> dict:
    qs = {q["id"]: q for q in questions(split)}
    rows = {i: r for i, r in read(file_for(model, split)).items() if i in qs}
    of = lambda *types: [r for i, r in rows.items() if qs[i]["type"] in types]
    percent = lambda xs: round(100 * sum(xs) / len(xs), 1) if xs else "-"
    facts, answered = of("direct", "lookalike"), [r for r in of("direct", "lookalike") if r["status"] == "answer"]
    total = sorted(seconds(r["ms"]) for r in rows.values())
    first = [r["ms"].get("first_word", 0) / 1000 for r in rows.values()]
    return {
        "questions": len(rows),
        "correct": percent([r.get("judge", {}).get("correct", False) for r in facts]) if any("judge" in r for r in facts) else "-",
        "cites the proof": percent([r["cited_right"] for r in answered]),
        "refuses when it should": percent([r["status"] == "not_found" for r in of("absent")]),
        "invents an answer": percent([r["status"] == "answer" for r in of("absent")]),
        "asks when unclear": percent([r["status"] == "ask" for r in of("unclear")]),
        "refuses by mistake": percent([r["status"] in ("not_found", "ask") for r in facts]),
        "stopped by the check": percent([r["status"] == "failed_check" for r in rows.values()]),
        "first word (s)": round(statistics.median(first), 1),
        "median (s)": round(statistics.median(total), 1),
        "p95 (s)": round(total[int(0.95 * (len(total) - 1))], 1),
        "tokens in / out": f"{statistics.mean(r['tokens_in'] for r in rows.values()):.0f} / {statistics.mean(r['tokens_out'] for r in rows.values()):.0f}",
    }


def table(split: str) -> None:
    models = sorted({p.name.removeprefix("answers-").removesuffix(f"-{split}.json") for p in RESULTS.glob(f"answers-*-{split}.json")})
    scores = {m: score(m, split) for m in models}
    print(f"| {split} questions | " + " | ".join(models) + " |\n|" + " --- |" * (len(models) + 1))
    for name in next(iter(scores.values()), {}):
        print(f"| {name} | " + " | ".join(str(s[name]) for s in scores.values()) + " |")


if __name__ == "__main__":
    split = "held" if "--held" in sys.argv else "dev"
    match [a for a in sys.argv[1:] if not a.startswith("--")]:
        case ["run", model]:
            run(model, split)
        case ["judge", model, by]:
            judge(model, by, split)
        case ["test-judge", by]:
            test_judge(by)
        case ["table"]:
            table(split)
        case _:
            print(__doc__)
