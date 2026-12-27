"""Scores the search alone, without any answer model.

    uv run python -m evals.search baseline            scores one setup on the dev questions
    uv run python -m evals.search baseline --details  also shows every miss
    uv run python -m evals.search gate                stops with an error if the search got worse (used on GitHub)
"""

import statistics
import sys
import time

from app.search import SearchConfig, rules, search
from evals.common import proves, questions
from evals.setups import SETUPS


def score(cfg: SearchConfig, split: str = "dev", details: bool = False) -> dict:
    rows, times = [], []
    search(questions(split)[0]["question"], cfg)  # the first search is slow, so it does not count
    for q in questions(split):
        if q["type"] == "absent":
            continue
        began = time.perf_counter()
        found = search(q["question"], cfg)
        times.append((time.perf_counter() - began) * 1000)
        ranks = [next((i for i, c in enumerate(found, 1) if proves(c, e)), None) for e in q["evidence"]]
        first = min((r for r in ranks if r), default=None)
        proof = {e["rbi_id"] for e in q["evidence"]}
        twins = {r["rbi_id"] for r in rules() if r["topic"] in {x["topic"] for x in rules() if x["rbi_id"] in proof}} - proof
        rows.append({
            "id": q["id"], "type": q["type"],
            "recall": sum(r is not None for r in ranks) / len(ranks),  # how much of the proof is in the results
            "mrr": 1 / first if first else 0,  # 1 when the proof is on top, 0.5 when second, ...
            "wrong_rule": q["type"] == "lookalike" and bool(found) and found[0]["rbi_id"] not in proof,
            "mixed": q["type"] == "lookalike" and any(c["rbi_id"] in twins for c in found),
            "top": [f"{c['rbi_id']}/{','.join(c['paras'][:2])}" for c in found],
        })
    if details:
        for r in rows:
            if r["recall"] < 1 or r["wrong_rule"]:
                print(f"  {r['id']:13} recall {r['recall']:.1f}  got {r['top']}")
    pick = lambda t: [r for r in rows if r["type"] == t]
    mean = lambda xs: round(100 * statistics.mean(xs), 1)
    return {
        "recall@5": mean([r["recall"] for r in rows]),
        **{f"recall {t}": mean([r["recall"] for r in pick(t)]) for t in ("direct", "lookalike", "unclear")},
        "mrr": mean([r["mrr"] for r in rows]),
        "wrong rule on top": mean([r["wrong_rule"] for r in pick("lookalike")]),
        "wrong rule in top 5": mean([r["mixed"] for r in pick("lookalike")]),
        "ms (median)": round(statistics.median(times)),
    }


# A little below today's 95.3 and 83.2: one lost question is allowed, two are not.
LIMITS = {"recall@5": 93.0, "mrr": 80.0}


def gate() -> None:
    result = score(SearchConfig(), details=True)
    print(result)
    problems = [f"{name} is {result[name]}, it must be at least {low}" for name, low in LIMITS.items() if result[name] < low]
    if result["wrong rule in top 5"] > 0:
        problems.append("a rule for the wrong institution is in the results")
    if problems:
        sys.exit("The search got worse: " + "; ".join(problems))
    print("Search quality is fine.")


if __name__ == "__main__":
    if "gate" in sys.argv:
        gate()
        sys.exit()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    split = "held" if "--held" in sys.argv else "dev"
    results = {name: score(SETUPS[name], split, "--details" in sys.argv) for name in args or SETUPS}
    print(f"\n| {split} questions | " + " | ".join(next(iter(results.values()))) + " |")
    for name, r in results.items():
        print(f"| {name} | " + " | ".join(str(v) for v in r.values()) + " |")
