# Decisions

What we chose, what we rejected, and why. New decisions are added as we build.

## Agreed with Ayush on 27 Dec 2026

### 1. RBI rules as the documents
- **Rejected:** developer docs (easy, but common) and health insurance (too close to agent-pwork).
- **Why:** public data, real users in fintech, and a hard search problem because many documents look alike.

### 2. Local model on the Mac
- **Rejected:** only using an API. Ayush already has several projects like that.
- **Why:** nothing leaves the machine and there is no daily limit. The price is a smaller model and slower answers.

### 3. Test Gemma 4 12B and Qwen3.5 9B
- **Rejected:** choosing from blog posts. Guides disagree, and none we found tested answers with citations.
- **Why:** our own questions are the only fair test for our own app.

### 4. Hosted model for the public demo
- **Rejected:** opening the Mac to the internet (works only while it is on, and is a security risk) and renting a server (monthly cost).
- **Why:** the link stays online, and it proves that the model can be swapped with one setting.

### 5. Postgres + pgvector
- **Rejected:** Chroma (keyword search and logs need other tools) and Qdrant (one more system to run).
- **Why:** vectors, word search, filters and logs live in one database.
- **Weak side:** Postgres word search is not BM25, the usual ranking method for keyword search. Phase 4 measures whether that matters.

### 6. 19 documents, not all 370
- **Why:** it includes the lookalike rules, and a person can still check the test answers by hand.

## Approved with the plan on 27 Dec 2026

### 7. No LangChain
- **Why:** the goal is to show how RAG works. With our own functions, every step can be explained and tested.
- **Weak side:** we write some code that a library would give us.

### 8. RBI web pages instead of PDFs
- **Why:** the PDF server refused our script, and we do not work around a block. The web page has the same rule with its chapters and paragraph numbers as text, so no PDF reading is needed.

### 9. Build the test set before improving the search
- **Why:** without a first score, nobody can say whether a change helped.

### 10. The other model acts as judge
- **Why:** a model may be too kind to its own answers, so Gemma judges Qwen and Qwen judges Gemma. Ayush marks about 25 answers by hand to check the judges.

## Made while building

### 11. No vector index
- **Rejected:** HNSW, the usual index for vectors.
- **Why:** it is faster but can miss results. We have about 1,600 chunks, and comparing with all of them takes about 5 ms. It becomes useful with far more chunks.

### 12. No word search
- **Why:** it lowered the scores in every form we tried. Numbers are in [phase 4](phase-4-better-search.md).

### 13. The proof is a quote, not a chunk number
- **Why:** chunk numbers change each time we cut the text in another way. A quote from the rule stays the same.

### 14. A failed check hides the answer
- **Rejected:** showing it with a warning.
- **Why:** people read the number and skip the warning. A wrong amount in a rule is worse than no answer.

### 15. Two small functions for two model providers
- **Changed from the plan:** we wanted to use the same request style for Ollama and Groq. Ollama's own style lets us set how much text the model can read and turn off its thinking step, so each provider has its own small function.

### 16. No reranker
- **Changed from the plan.** From our top 10 it could win one question of 43 at most. Numbers are in [phase 4](phase-4-better-search.md).

### 17. Embeddings are saved in the repo
- **Rejected:** computing them on each new computer.
- **Why:** GitHub can check the search quality without a model, and a fresh start takes seconds. The file is 3.3 MB.
- **Price:** after a change to the chunks or the test questions, run `uv run python -m app.save_embeddings`.
