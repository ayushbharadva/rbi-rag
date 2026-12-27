# Phase 0: Setup

**Goal:** a project that anyone can start, with tests that run by themselves.

| Step | What | Why |
| --- | --- | --- |
| 1 | Python 3.13 with `uv` | `uv.lock` pins every package, so it works the same on every computer |
| 2 | Postgres 18 with pgvector in Docker, port 5434 | 5432 and 5433 were taken. This image was already on the Mac |
| 3 | `app/config.py` holds all settings | One place to look. Secrets come from `.env`, which is never committed |
| 4 | GitHub runs the tests on every push | A mistake shows up in about a minute, not in the demo |

```bash
docker compose up -d --wait db
uv sync
uv run pytest
```

**Interview question: why Postgres and not a vector database?**
We have about 1,600 chunks. Postgres keeps vectors, filters, logs and saved answers in one place. A separate vector database would be one more system to run, for a problem we do not have.
