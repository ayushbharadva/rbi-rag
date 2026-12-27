# RBI Rulebook RAG

Ask a question about RBI (Reserve Bank of India) rules in plain English. Get a short answer with the exact paragraph it came from, or an honest "I could not find this". The model runs on your own computer.

**In progress.** Search, API and web page work. The answers of the two local models are not scored yet. See [PLAN.md](PLAN.md).

## The interesting part

RBI publishes almost the same rule separately for banks, NBFCs, payments banks and others, but with different numbers:

> **Up to what amount can a reported fraud case be closed?**
> Commercial bank: ₹1 crore. NBFC: ₹25 lakh.

A simple RAG mixes them up. This one was measured and improved step by step:

| Search | Finds the proof (recall@5) | Shows a rule for the wrong institution |
| --- | --- | --- |
| Simple RAG | 81.4% | 84.6% |
| + cut along paragraphs | 88.4% | 84.6% |
| + label on each chunk | 95.3% | 84.6% |
| + leave out lookalike rules | **95.3%** | **0%** |

Measured on the 43 development questions that have an answer in the rules. The second column counts the 13 of them about lookalike rules. Hybrid search and a reranker were tested or calculated, and left out: [why](docs/phase-4-better-search.md).

## How it works

```mermaid
flowchart LR
    Q[Question] --> I[Who is it about?] --> S[Search in Postgres<br/>without lookalike rules] --> M[Local model<br/>answers, asks back or refuses] --> C[Code checks<br/>citations and numbers] --> A[Answer beside<br/>the RBI paragraph]
```

If a number in the answer is not in the cited paragraph, the answer is not shown.

## Start it

You need Docker, [Ollama](https://ollama.com) and about 8 GB of free memory.

```bash
ollama pull qwen3-embedding:0.6b
```

```bash
ollama pull qwen3.5:9b
```

```bash
docker compose up -d --build --wait
```

Then open http://localhost:3100.

## Read more

- [Docs](docs/README.md): each step with the reason
- [Architecture](docs/architecture.md): diagrams
- [Interview stories](docs/interview-stories.md): what went wrong and how it was fixed

Built with Python, FastAPI, Postgres with pgvector, Ollama and Next.js. No RAG framework, so every step is visible in `app/`.

## Source and limits

The 19 pages in `data/raw/` are unmodified copies from the [Reserve Bank of India website](https://www.rbi.org.in/Scripts/BS_ViewMasterDirections.aspx), saved on 27 December 2026. RBI is the source of all rule text and does not endorse this project. Rules change, so check the current version on RBI's site. This is not legal advice.
