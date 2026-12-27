# Phase 6: The app

**Status: works with a stand-in model. Still to do: try it with the real model.**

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
