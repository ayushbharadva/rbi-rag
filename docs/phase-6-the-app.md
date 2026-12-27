# Phase 6: The app

**Status: done. Tested in Docker with the real Qwen 3.5 9B.**

## API (`app/main.py`)
| Address | What it does |
| --- | --- |
| `POST /api/ask` | Answers a question as a stream of events |
| `GET /api/paragraph/{id}` | The full RBI paragraph around a chunk |
| `POST /api/feedback` | Saves "was this right?" |
| `GET /api/health` | Says which part is broken |

The stream (SSE, Server-Sent Events: the server keeps sending small messages over one normal request):

```
event: sources   the 5 paragraphs, right after the search
event: token     "At least "
event: token     "once every "
event: done      final text, status, times
```

**Why SSE and not WebSocket?** Only the server has to keep talking. SSE is plain HTTP, so it needs no extra setup.

## Streaming against checking
Words appear while the model writes, but we can only check a finished answer. So the text is grey and marked "Writing, not checked yet". When the check passes, it turns black with "Citations checked". If it fails, the text is replaced.

## Protection
| Risk | What we do |
| --- | --- |
| One visitor asks non-stop | 10 questions a minute for each visitor. Set `PROXIES=1` on a public host ([story 8](interview-stories.md)) |
| Everybody asks at once | At most 4 at the same moment, then "please try again" |
| The same question again | A saved answer. It is thrown away if the model, prompt, search or rules change |
| Instructions hidden in a question | The prompt says to ignore them, and the checks still apply |
| Keeping personal questions | The log is deleted after 30 days |

## Tested by breaking it
- **Database stopped:** the app says "The rule database is not available right now", and works again after a restart of the database, without restarting the app.
- **Made-up number:** blocked.
- **Made-up visitor address:** 12 questions with 12 false addresses. Number 11 and 12 are blocked.
- **Model stopped:** says that the model is not available, and that this does not mean the rules have no answer.

## Tested with the real model
In the browser, through all three containers, on this Mac:

| We asked | What happened | Time |
| --- | --- | --- |
| Up to what amount can an NBFC close a fraud case? | ₹25 lakh, NBFCs para 51 | 6.8 s |
| Then: "And for a commercial bank?" | Understood as a full question. ₹1 crore, Commercial Banks para 57 | 7.5 s |
| What is the current repo rate? | "I could not find this" | 4.4 s |
| Do we need RBI approval to start issuing credit cards? | Asked back: an NBFC or a commercial bank? | 5.4 s |
| Then: "An NBFC" | Yes, prior approval is needed, NBFCs para 7 | 7.2 s |

Memory: 7.8 GB for Qwen and 1.2 GB for the embedding model.

The real model also showed a bug that the stand-in never did: [story 10](interview-stories.md).

## Web page (`web/`)
A click on a citation opens the real RBI paragraph beside the answer, with the used passage marked. A user can check an answer without trusting us.

## Docker
```bash
docker compose up -d --build --wait     # then open http://localhost:3100
```

| Container | What | Reachable from |
| --- | --- | --- |
| `rbi-rag-web` | The page. Passes `/api` on to the API | this computer, port 3100 |
| `rbi-rag-api` | Loads the rules at the first start, then answers | only the other containers |
| `rbi-rag-db` | Postgres | this computer, port 5434 |

**Ollama stays outside Docker.** On a Mac, Docker cannot use the graphics chip, so a model inside a container would run on the processor only, much slower.
