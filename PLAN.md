# RBI Rulebook RAG: plan

**Status: approved by Ayush on 27 December 2026. Phases are ticked as they are finished.**

## What we are building

Ask a question about RBI rules in plain English. Get a short answer with the exact paragraph it came from, or an honest "I could not find this".

Example:

> **You:** How often must a bank update KYC for high-risk customers?
> **App:** At least once every two years. *[Commercial Banks – KYC Directions, 2025, para 42]*

RAG (Retrieval-Augmented Generation) means: find the right text first, then let the model answer only from that text.

## Why this project is good for interviews

RBI publishes almost the same rule separately for each type of institution: KYC for commercial banks, KYC for NBFCs, KYC for payments banks, and so on. A basic RAG can easily pick the right paragraph from the **wrong document**. The answer looks correct, has a citation, and is still wrong for the person who asked.

So the story is: *"I built a basic version, measured where it failed, fixed it step by step, and can show the numbers."*

## What is already decided

| Topic | Choice |
| --- | --- |
| Documents | 19 RBI rules about fintech (list at the end) |
| Model on the Mac | Test Gemma 4 12B and Qwen3.5 9B, keep the winner |
| Model for the public demo | An open model on Groq's free tier, through the same code |
| Database | Postgres + pgvector |
| Finish line | Full app in Docker and on GitHub, then a live link |
| Way of working | Build straight through, document every step |

## What I propose (approve or change)

| Topic | Proposal | Why |
| --- | --- | --- |
| Name | `rbi-rag`, a **public** GitHub repo | Short, and says what it is |
| Framework | No LangChain. Our own small Python functions | You can explain every line in an interview |
| Backend | Python 3.13, FastAPI, `uv` | You know them. Your notes say some AI packages do not support 3.15 yet |
| Web page | Next.js | Matches your roadmap and your React skills |
| Running models | Ollama, installed directly on the Mac | Docker on a Mac cannot use the graphics chip, so it would be slow |
| Tests of quality | `pytest` and our own scoring code | Shows that you understand the metrics, not only a tool |
| Logs | One Postgres table with the time and tokens of each step | One less service to run |

## Phases

Each phase ends the same way: run it, test it, write the docs, log any story, commit and push.

### ✅ Phase 0: Setup
- Repo, Postgres in Docker (port 5434, because 5432 and 5433 are taken), settings, first automatic test run on GitHub.
- **Done when:** one command starts the database and the tests pass on GitHub.

### ✅ Phase 1: Read the RBI rules
- Save the 19 web pages once. Split each into chapters and numbered paragraphs, and keep tables readable.
- Cut the text into chunks (small pieces) and store them with document name, institution type, chapter, paragraph and date.
- **Done when:** all 19 are stored, running it twice creates no duplicates, and hand-checked paragraphs match the website.

### ✅ Phase 2: Basic RAG, end to end
- The simplest version: turn the question into numbers (an embedding), find the closest chunks, let the local model answer.
- **Done when:** a question in the terminal gets an answer. This is our **baseline**, the version that every improvement is compared with.

### ✅ Phase 3: Test set, before any improvement
- About 60 questions with known answers: normal, lookalike institutions, unclear, and not in the documents.
- Some questions are held back and used only at the end, so we do not tune for the test.
- **Done when:** the baseline has scores and we have sorted its failures into types.

### ✅ Phase 4: Better search
- Add one thing at a time and measure each: keyword search, institution filter, reranking (a second model re-sorts the results), and two ways of chunking.
- **Done when:** a table shows what each step gained and what it cost in time. Anything that does not help is removed.

### Phase 5: Answers you can trust
- Every claim needs a citation, and code checks that the citation is real.
- If the text is not enough, refuse. If the institution is unclear, ask which one.
- Compare Gemma and Qwen on the same questions.
- **Done when:** answer scores are in and one model is chosen with numbers.
- **Needs you:** mark about 25 answers right or wrong yourself. We use this to check whether the AI judge can be trusted.

### ✅ Phase 6: The app
- FastAPI with streaming (words appear as they are written), follow-up questions, limits, saved answers and logs.
- Next.js chat page that opens the source paragraph beside the answer.
- **Done when:** the app starts with one Docker command (plus Ollama) and handles a stopped model or database without crashing.

### Phase 7: Quality gate and live link
- GitHub fails the build if search quality drops. It checks search only, because a 7 GB model does not fit there. Answer scores run on the Mac.
- Put the demo online with a hosted model.
- **Needs you:** create the hosting account and enter the Groq key yourself.
- **Main risk:** free hosts have little memory, and search also needs small models. We measure this in Phase 4 and pick models that fit.

### Phase 8: Interview pack
- README with the scores on top, a 2-minute demo script, finished stories, and likely questions with answers from our real results.

## The docs folder

| File | What it holds |
| --- | --- |
| `docs/architecture.md` | Diagrams of the system and each flow |
| `docs/decisions.md` | What we chose, what we rejected, and why |
| `docs/interview-stories.md` | Real problems, how we found them, how we fixed them |
| `docs/phase-0.md`, `phase-1.md`, ... | Every step of a phase: what, why, and a real example |

Rule for all of them: only things that really happened. No invented bugs and no invented numbers.

## What approval allows

1. **Downloads:** Ollama, Gemma 4 12B (about 7.7 GB), Qwen3.5 9B (about 6.6 GB), Qwen3 embedding model (639 MB), one or two reranking models (up to about 2.5 GB, estimated), and the usual Python and Node packages.
2. **RBI pages:** 19 public web pages from rbi.org.in, one at a time, saved once. RBI allows copying without changes if it is named as the source, so the original pages go into the repo with credit.
3. **GitHub:** create the public repo `ayushbharadva/rbi-rag` and push after each phase.

## The 19 documents

| Topic | For whom | RBI page id |
| --- | --- | --- |
| Know Your Customer | Commercial banks | 13141 |
| Know Your Customer | NBFCs | 12943 |
| Know Your Customer | Small finance banks | 13109 |
| Know Your Customer | Payments banks | 13090 |
| Credit and debit cards | Commercial banks | 13155 |
| Credit cards | NBFCs | 12956 |
| Digital payment security | Commercial banks | 13642 |
| Digital payment security | NBFCs | 13591 |
| Digital payment security | Non-bank payment operators | 13751 |
| Outsourcing risk | Commercial banks | 13139 |
| Outsourcing risk | NBFCs | 12941 |
| Fraud risk | Commercial banks | 13641 |
| Fraud risk | NBFCs | 13590 |
| Customer protection in digital payments | See document | 13807 |
| Card-based transactions | See document | 13760 |
| E-mandates (automatic payments) | See document | 13374 |
| Authentication of digital payments | See document | 12898 |
| Payment aggregators | Payment aggregators | 12896 |
| Prepaid payment instruments (wallets) | Wallet issuers | 12156 |
