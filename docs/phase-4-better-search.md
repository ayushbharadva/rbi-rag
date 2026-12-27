# Phase 4: Better search

**Rule:** change one thing, measure, keep it only if it helps.

43 dev questions that have an answer in the rules:

| Setup | recall@5 | MRR | wrong rule on top | wrong rule in top 5 | Kept? |
| --- | --- | --- | --- | --- | --- |
| Baseline: fixed size | 81.4 | 60.9 | 38.5 | 84.6 | |
| Cut along paragraphs | 88.4 | 72.2 | 7.7 | 84.6 | yes |
| + label on each chunk | 95.3 | 82.1 | 0 | 84.6 | yes |
| + skip lookalike rules | **95.3** | **83.2** | **0** | **0** | yes |
| + Postgres word search | 81.4 | 59.7 | 0 | not measured | no |
| + BM25 word search | 90.7 | 73.7 | 0 | not measured | no |
| + BM25 with low weight (0.3) | 94.2 | 77.5 | 0 | not measured | no |

```bash
uv run python -m evals.search             # all setups
uv run python -m evals.search baseline --details
```

## What helped, and why

**Paragraphs.** A fixed-size chunk mixes the end of one topic with the start of the next. Its embedding is then a blur of both.

**Label.** The sentence "at least once in every two years" is the same in four KYC rules. The label adds the one thing that differs: who it is for.

**Skipping lookalikes** (`twins_to_skip` in `app/search.py`). If the question says "NBFC", we leave out the KYC rules of banks, but only because an NBFC version exists. If there is no NBFC version, nothing is removed, because the answer may be there.

```
"NBFC ... KYC"   skip KYC for commercial, payments and small finance banks
                 keep everything about topics that have no NBFC version, such as wallets
```

## What did not help

**Word search.** This is the textbook advice ("always use hybrid search"), and it made results worse. Words such as "bank" and "customer" are in nearly every chunk, so the word search adds noise. Postgres' own ranking does not know that a rare word matters more. We wrote BM25 in SQL, which does know this. It was better, but still below search by meaning alone.

That does not mean hybrid search is bad. It means it did not help **here**, with these questions and this embedding model. People who search for exact circular numbers might need it.

## What is still missed
Two dev questions. Example: "Someone **inside the wallet company stole** from my wallet". The rule says "contributory fraud / negligence on the part of the issuer". The words and the style are too far apart.
