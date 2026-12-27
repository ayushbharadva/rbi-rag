# Phase 3: The test set

**Goal:** know how good the system is, before changing anything.

78 questions in `evals/golden.jsonl`:

| Type | Count | What should happen | Example |
| --- | --- | --- | --- |
| direct | 38 | Answer | How long is a cheque valid at a commercial bank? |
| lookalike | 19 | Answer from the right institution's rule | Up to what amount can an **NBFC** close a fraud case? |
| unclear | 6 | Ask back | Up to what amount can a fraud case be closed? |
| absent | 15 | Refuse | What is the current repo rate? |

## How a question is stored
```json
{"id": "lookalike-02", "question": "Up to what amount can an NBFC close a reported fraud case ...?",
 "answer": "₹25 lakh.",
 "evidence": [{"rbi_id": 13590, "para": "51", "quote": "close those reported fraud cases involving amount up to ₹25 lakh"}]}
```

**Why store the exact quote?** A chunk counts as found only if it comes from the right rule **and** contains the quote. This works for every way of cutting the text, so the comparison is fair. A test checks that each quote really is in the RBI text.

## Two groups
- **dev** (53 questions): we look at these while improving.
- **held** (25 questions): not looked at until the end. If we only improve what we can see, we fool ourselves.

## What the numbers mean
| Name | Meaning |
| --- | --- |
| recall@5 | Is the proof in the 5 chunks that the model reads? |
| MRR | How high is it? 1 = first place, 0.5 = second place |
| wrong rule on top | The best result is a lookalike for another institution |
| wrong rule in top 5 | At least one of the 5 is such a lookalike |

## First score (baseline, dev questions)
| recall@5 | MRR | wrong rule on top | wrong rule in top 5 |
| --- | --- | --- | --- |
| 81.4 | 60.9 | 38.5 | 84.6 |

So the idea behind this project was right: a basic RAG often shows the model the wrong institution's rule.

**Honest limit:** these are few questions, and an AI wrote them from the rules. One dev question is about 2 points of recall, so a small difference may be luck.
