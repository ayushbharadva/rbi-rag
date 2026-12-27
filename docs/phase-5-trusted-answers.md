# Phase 5: Answers you can trust

**Status: both models are scored on the 53 development questions. Still to do: Ayush marks about 25 answers by hand, then we choose the model and run the held-back questions once.**

## The checks (`app/check.py`)
The model wrote the answer, so we do not ask the model whether it is right. Plain code checks it:

1. There is at least one citation.
2. Each cited source exists.
3. Each **number** in the answer is in the cited text. "₹1,00,000/-", "1 lakh" and "one lakh" count as the same.

If a check fails, the user does not see the answer. They see "could not confirm" and the paragraphs.

```
Model writes:  "The limit is ₹99 crore [1]."
Source 1 says: "... up to ₹25 lakh ..."
Result:        blocked. The number 990000000 is not in the cited text
```

**What the checks cannot see:** an answer with the right number and the wrong meaning. That is why we also score answers with a judge and by hand.

## Why there is no "refuse if the score is low" rule
It sounds easy: if the best chunk is not similar enough, refuse. We measured it:

| Question | Best similarity |
| --- | --- |
| Has an answer: "Someone inside the wallet company stole..." | 0.38 |
| Has **no** answer: "What fine must an NBFC pay...?" | 0.78 |

No limit separates these two. A question can be close to a topic without being answered by it. So the model reads the text and decides.

## Qwen 3.5 9B against Gemma 4 12B
53 development questions: 39 with an answer in the rules, 4 unclear, 10 without an answer.

| | Qwen 3.5 9B | Gemma 4 12B |
| --- | --- | --- |
| Correct, of 39 | 32 (82.1%) | 34 (87.2%) |
| Wrong fact in an answer it gave | 0 | 0 |
| Cites the paragraph with the proof | 100% | 100% |
| Asks back or refuses, but could have answered | 7 of 39 | 5 of 39 |
| Refuses when the rules have no answer | 8 of 10 | 9 of 10 |
| Writes an answer when the rules have none | 0 of 10 | 1 of 10 |
| Asks back when the question is unclear | 4 of 4 | 3 of 4 |
| Typical waiting time, same 12 questions, on mains power | 10.5 s | 14.5 s |

**How to read this:**
- **Quality is a tie.** The difference is two questions of 39. That is too small to call a winner.
- **Qwen is faster.** It needs about a quarter less time.
- **Both fail on the safe side.** They ask or refuse too often. They did not give a wrong amount or time limit.
- **Gemma's one bad case:** "How much can my bank charge me for not keeping a minimum balance?" It said that the sources give no amount, and then talked about credit cards. Not false, but it should have refused.

**Waiting time depends on the state of the Mac.** Single questions on the page took 4 to 8 seconds. The speed test ran right after a long scoring run. So compare the two models with each other, not with another computer.

### The prompt changed both models, in opposite directions
The first prompt was vague about when to refuse and when to ask. We made it clearer after reading Qwen's mistakes. To be fair, Gemma ran with both versions too.

| | Qwen, first | Qwen, final | Gemma, first | Gemma, final |
| --- | --- | --- | --- | --- |
| Correct | 82.1% | 82.1% | 71.8% | 87.2% |
| Refuses when it should | 40% | 80% | 100% | 90% |
| Asks when unclear | 75% | 100% | 100% | 75% |

Qwen talked too much, and became more careful. Gemma was too careful, and answers more now. After this change we stopped, because more changes would only fit the prompt to these questions. The held-back questions will show if it works for others.

### Can we trust the judge?
Each model judges the other one, never itself. First we tested the judges with 34 right answers, and the same 34 answers with one number changed. Both judges accepted all right ones and caught all wrong numbers.

**That test is easy.** It does not check a wrong condition. So we wrote 7 harder wrong answers by hand: the number is right, but the condition or the meaning is not. Each judge caught 6 of 7, and both missed the same one. So a judge can be too kind when only a condition is wrong.

What else we did:
- Claude read all 66 answers that the judge marked, next to the right ones, and found no wrong fact.
- One judgement on the first prompt looks too strict: "must inform you and wait 30 days before closing" was marked wrong.
- Neither replaces a person. Ayush marks 25 answers with `uv run python -m evals.label`. The 7 wrong ones are hidden among them. Without them, a judge that always says "right" would look perfect.

### Mistakes that both models make
| Question | What happens |
| --- | --- |
| "How fast must a **wallet company** resolve a complaint?" | RBI writes "Prepaid Payment Instrument issuer". Both models ask which one is meant |
| "My startup collects payments for shops. How much must it be worth?" | Same: RBI writes "Payment Aggregator" |
| "Someone inside the wallet company stole from me" | The search does not find the paragraph, so no model can answer |

The first two are about everyday words against RBI words. A short word list in the prompt could help. That is an idea, not measured.

## Try it
```bash
uv run python -m evals.answers table
```
