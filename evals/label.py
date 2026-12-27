"""You mark answers as right or wrong. This shows whether the AI judge can be trusted.

    uv run python -m evals.label          marks about 25 answers; stop any time with q, it continues where you stopped
    uv run python -m evals.label agree    compares your marks with the judge
"""

import json
import random
import sys

from evals.answers import EXPECTED, RESULTS, read
from evals.common import questions

LABELS = RESULTS / "labels.json"


def candidates() -> list[tuple[str, dict, dict]]:
    qs = {q["id"]: q for q in questions()}
    rows = [(f"{p.stem}:{i}", qs[i], r) for p in sorted(RESULTS.glob("answers-*.json")) for i, r in read(p).items()
            if r["status"] == "answer" and "judge" in r and EXPECTED[qs[i]["type"]] == "answer"]
    random.Random(7).shuffle(rows)
    wrong = [r for r in rows if not r[2]["judge"]["correct"]]  # these are rare, and they matter most
    right = [r for r in rows if r[2]["judge"]["correct"]]
    chosen = wrong[:10] + right[: 25 - len(wrong[:10])]
    random.Random(8).shuffle(chosen)  # so that the order does not give away what the judge said
    return chosen


def agree() -> None:
    labels = read(LABELS)
    pairs = [(labels[k], r["judge"]["correct"]) for k, _, r in candidates() if k in labels]
    same = sum(a == b for a, b in pairs)
    print(f"{same} of {len(pairs)} the same ({100 * same / max(1, len(pairs)):.0f}%)")
    print("judge said right, you said wrong:", sum(b and not a for a, b in pairs))
    print("judge said wrong, you said right:", sum(a and not b for a, b in pairs))


if __name__ == "__main__":
    if "agree" in sys.argv:
        agree()
        sys.exit()
    labels, rows = read(LABELS), candidates()
    for n, (key, q, r) in enumerate(rows, 1):
        if key in labels:
            continue
        print(f"\n--- {n} of {len(rows)}\nQuestion: {q['question']}\nCorrect:  {q['answer']}\nRBI text: {q['evidence'][0]['quote']}\n\nAI said:  {r['text']}")
        while (key_pressed := input("\nIs the AI answer right? y / n / q: ").strip().lower()) not in ("y", "n", "q"):
            pass
        if key_pressed == "q":
            break
        labels[key] = key_pressed == "y"
        LABELS.write_text(json.dumps(labels, indent=1) + "\n")
    print(f"\n{len(labels)} marked. Now run:  uv run python -m evals.label agree")
