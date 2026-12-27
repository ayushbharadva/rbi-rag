# Architecture

**This is the planned design. Each phase updates it to match what was really built.**

## 1. The whole system

```mermaid
flowchart LR
    U[User] --> W[Next.js chat page]
    W -->|question| A[FastAPI backend]
    A -->|answer, word by word| W
    A <--> P[(Postgres + pgvector<br/>chunks, embeddings, logs)]
    A --> E[Small search models<br/>embedding and reranker]
    A --> S{Which model?<br/>one setting}
    S -->|on the Mac| O[Ollama<br/>Gemma or Qwen]
    S -->|public demo| G[Groq<br/>open model]
```

- The web page never talks to a model or the database directly, so keys and limits stay on the server.
- Ollama and Groq both accept the same style of request. Changing the model is a setting, not new code.

## 2. Preparing the documents (runs once, and again when RBI changes a rule)

```mermaid
flowchart TD
    A[19 RBI web pages] --> B[Save the original page]
    B --> C[Read the structure<br/>chapter, paragraph number, table]
    C --> D[Cut into chunks<br/>along paragraph borders]
    D --> E[Add a label to each chunk<br/>document, institution, chapter]
    E --> F{Seen this exact<br/>text before?}
    F -->|yes| G[Skip]
    F -->|no| H[Create embedding]
    H --> I[(Postgres)]
```

**Why add a label?** The same sentence can appear in several KYC documents. Without the label, their embeddings are nearly identical and search cannot tell them apart.

## 3. Answering a question

```mermaid
flowchart TD
    Q[Question] --> C1[Check length and limits]
    C1 --> R[Make a follow-up question complete]
    R --> I[Find the institution type]
    I --> V[Search by meaning<br/>embeddings]
    I --> K[Search by words<br/>Postgres full text]
    V --> M[Merge both lists<br/>reciprocal rank fusion]
    K --> M
    M --> X[Rerank<br/>keep the best few]
    X --> D{Is the text enough?}
    D -->|no| N[Say: I could not find this]
    D -->|differs by institution| T[Ask: which institution?]
    D -->|yes| L[Model writes the answer<br/>with citations]
    L --> Z{Are the citations real?}
    Z -->|yes| OUT[Show answer and sources]
    Z -->|no| N
```

### One question, step by step

*"How often must a bank update KYC for high-risk customers?"*

1. **Institution:** "a bank" points to commercial banks, not NBFCs.
2. **Search by meaning** finds text about "periodic updation", even though the user wrote "update".
3. **Search by words** finds exact terms such as "high-risk" and "KYC".
4. **Merge and rerank** should put paragraph 42 of the Commercial Banks KYC rule on top.
5. **Model** answers "at least once every two years" and cites paragraph 42.
6. **Check:** paragraph 42 really was in the text given to the model, so the answer is shown.

**Open problem:** words appear while the model is still writing, but the citation check needs the finished answer. Phase 6 must solve this, for example by marking the answer "checking sources" until the check is done.

## 4. Measuring quality

```mermaid
flowchart LR
    T[About 60 questions<br/>with known answers] --> S1[Test the search<br/>right paragraph in the top 5?]
    T --> S2[Test the answer<br/>true to the text? real citation?<br/>refuses when it should?]
    S1 --> R[Score table]
    S2 --> R
    R --> F[Read the failures<br/>fix the biggest type first]
    F --> T
```

**Why test search and answers separately?** If the right paragraph was never found, a better model cannot help. Two scores show which half is broken.

## 5. Where things run

| Part | On the Mac | Public demo |
| --- | --- | --- |
| Web page, API, database | Docker | Free hosting, chosen in Phase 7 |
| Model that writes answers | Ollama, outside Docker | Groq |
| Embedding and reranking | On the Mac | Must fit the host's memory |

The Mac has 16 GB of memory and an answer model uses about 7 to 8 GB, so only one of the two answer models is loaded at a time.
