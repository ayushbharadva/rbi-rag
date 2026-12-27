# Phase 5: Answers you can trust

**Status: the code is ready and tested with a pretend model. Scores with the real models are still to come.**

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
