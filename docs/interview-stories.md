# Interview stories

Real problems from this project, written down when they happen. Nothing here is invented.

Each story has the same shape:

- **Problem:** what went wrong
- **How we found it:** the clue
- **Fix:** what we changed, and what we tried that failed
- **Result:** the number before and after
- **Say it in 30 seconds:** the short version for an interview

## Which story answers which question

| Interview question | Story |
| --- | --- |
| What was the hardest part? | *Filled in when it happens* |
| Tell me about a difficult bug | *Filled in when it happens* |
| Tell me about a decision you changed | Story 1 |
| How did you choose your data? | Story 2 |
| What would you do differently? | *Filled in at the end* |

---

## Story 1: The PDFs we could not download

- **Problem:** the plan was to read RBI's PDFs. The PDF server closed the connection when our script asked for one.
- **How we found it:** before planning the work, we tested one PDF and one web page of the same rule. The PDF failed. The web page loaded in under a second.
- **Fix:** use the web pages. We did not try to get around the block.
- **Result:** a simpler system. The page already has chapters and paragraph numbers as text, which is what citations need.
- **Say it in 30 seconds:** "I tested the data source before designing around it. The PDFs were blocked for scripts, but the web version had the same rule with better structure. That removed the whole PDF-reading step."

## Story 2: Many documents that look the same

- **Problem:** RBI has separate KYC rules for commercial banks, NBFCs, small finance banks, payments banks and more. A search can find the right paragraph in the wrong document.
- **How we found it:** we listed all the rules on RBI's site before choosing, and saw the same titles repeated for each institution type.
- **Fix:** planned: label every chunk with its institution, filter by it, and ask the user when it is unclear.
- **Result:** *open. Phase 3 measures how often the basic version gets this wrong, and Phase 4 measures the fix.*
