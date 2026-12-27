"""You mark answers as right or wrong. This shows whether the AI judges can be trusted.

    uv run python -m evals.label          marks 25 answers; stop any time with q, it continues where you stopped
    uv run python -m evals.label agree    compares your marks with the judges
    uv run python -m evals.label judge    lets both judges mark the planted answers (already done, saved)

Some answers are wrong on purpose (planted.json). Without them, a judge that says "right" to everything would look perfect.
"""

import random
import sys
from collections import defaultdict

from app.config import ROOT
from evals.answers import EXPECTED, RESULTS, read, verdict, write
from evals.common import questions

LABELS = RESULTS / "labels.json"
PLANTED = ROOT / "evals" / "planted.json"
PLANTED_MARKS = RESULTS / "planted-judged.json"
JUDGES = ["gemma4:12b", "qwen3.5:9b"]
RULES = """You see a question, the right answer, and what the AI said.

  y  the AI gives the same facts. Other words and extra detail are fine
  n  an amount, time limit, condition or institution is different, or the main point is missing
  t  show the full RBI text first
  q  stop. Your marks are saved, and the next start continues here

Some answers are wrong on purpose, so read the conditions too, not only the numbers."""


def judged(folder) -> list[tuple[str, dict, str, dict[str, bool]]]:
    """(key, question, the AI's answer, {judge: did it say right?})"""
    qs = {q["id"]: q for q in questions()}
    return [(f"{folder.name}/{p.stem}:{i}", qs[i], r["text"], {r["judge"]["by"]: r["judge"]["correct"]})
            for p in sorted(folder.glob("answers-*.json")) for i, r in read(p).items()
            if r["status"] == "answer" and "judge" in r and EXPECTED[qs[i]["type"]] == "answer"]


def candidates(total: int = 25) -> list[tuple[str, dict, str, dict[str, bool]]]:
    qs, marks = {q["id"]: q for q in questions()}, read(PLANTED_MARKS)
    planted = [(f"planted:{i}", qs[i], text, marks.get(i, {})) for i, text in read(PLANTED).items()]
    final = judged(RESULTS)
    said_wrong = [c for c in final + judged(RESULTS / "first-prompt") if not all(c[3].values())]  # rare, and they matter most
    said_right = [c for c in final if all(c[3].values())]
    random.Random(7).shuffle(said_right)
    chosen = planted + said_wrong[:5]
    chosen += said_right[: total - len(chosen)]
    random.Random(8).shuffle(chosen)  # the order must not give anything away
    return chosen


def judge_planted() -> None:
    qs, marks = {q["id"]: q for q in questions()}, read(PLANTED_MARKS)
    for by in JUDGES:
        for i, text in read(PLANTED).items():
            if by not in marks.setdefault(i, {}):
                marks[i][by] = verdict(qs[i]["question"], qs[i]["answer"], text, by)
                write(PLANTED_MARKS, marks)


def agree() -> None:
    labels, pairs = read(LABELS), defaultdict(list)
    for key, q, text, said in candidates():
        if key not in labels:
            continue
        for by, right in said.items():
            pairs[by].append((labels[key], right))
            if labels[key] != right:
                print(f"{by} said {'right' if right else 'wrong'}, you said {'right' if labels[key] else 'wrong'}: {q['question']}\n    {text}\n")
    for by, both in pairs.items():
        print(f"{by}: same as you in {sum(a == b for a, b in both)} of {len(both)}. "
              f"Too kind: {sum(b and not a for a, b in both)}. Too strict: {sum(a and not b for a, b in both)}.")


def paragraphs() -> dict[str, str]:
    """The RBI paragraphs with the proof for each question, as the models saw them."""
    return {i: "\n\n".join(r["cited_text"]) for p in sorted(RESULTS.glob("answers-*.json"))
            for i, r in read(p).items() if r["cited_right"]}


def mark() -> None:
    labels, rows, rbi = read(LABELS), candidates(), paragraphs()
    print(RULES)
    for n, (key, q, text, _) in enumerate(rows, 1):
        if key in labels:
            continue
        print(f"\n--- {n} of {len(rows)}\nQuestion: {q['question']}\nRight:    {q['answer']}\nAI said:  {text}")
        while (pressed := input("\ny / n / t / q: ").strip().lower()) not in ("y", "n", "q"):
            if pressed == "t":
                print(f"\n{rbi[q['id']]}")
        if pressed == "q":
            break
        labels[key] = pressed == "y"
        write(LABELS, labels)
    print(f"\n{sum(key in labels for key, *_ in rows)} of {len(rows)} marked.")
    if all(key in labels for key, *_ in rows):
        print("Done. Now run:  uv run python -m evals.label agree")


if __name__ == "__main__":
    {"agree": agree, "judge": judge_planted}.get(sys.argv[1] if len(sys.argv) > 1 else "", mark)()
