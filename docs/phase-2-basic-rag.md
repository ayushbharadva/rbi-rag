# Phase 2: Basic RAG

**Goal:** the simplest version that works from question to answer. Everything later is compared with it.

## 1. Search by meaning
An **embedding** is a list of numbers that stands for the meaning of a text. Similar meaning gives similar numbers.

```
"By when is a failed UPI payment returned?"  ──>  [0.02, -0.11, ...]
                                                        │ compare with every chunk
"Auto reversal by the bank latest on T + 1 day" ──> [0.03, -0.09, ...]   close = good match
```

- Model: `qwen3-embedding:0.6b`, running on the Mac through Ollama.
- It wants a short hint in front of a **question**, but not in front of documents. Leaving that out is an easy mistake.
- We compare with every chunk and use no special vector index. With 1,628 chunks the whole search takes about 5 ms.

## 2. Let the model write (`app/answer.py`)
The model gets the 5 best chunks, numbered, and three possible first words:

```
ANSWER      the sources answer the question
ASK         the answer depends on something the user did not say
NOT_FOUND   the sources do not answer it
```

**Why a first word and not JSON?** We can read the first word at once and still show the rest word by word. JSON is only complete at the end.

## 3. One switch for the model (`app/llm.py`)
The app only knows `stream(messages)`. Behind it are two small functions, one for Ollama and one for Groq.

If the model is off, the app says so. It never says "not found", because that would be a false statement about the rules.
