# Architecture

**This shows what is built. Running everything in Docker and the public demo are still to come.**

## 1. The whole system

```mermaid
flowchart LR
    U[User] --> W[Next.js chat page]
    W -->|question| A[FastAPI backend]
    A -->|answer, word by word| W
    A <--> P[(Postgres + pgvector<br/>chunks, embeddings, logs)]
    A --> E[Small embedding model]
    A --> S{Which model?<br/>one setting}
    S -->|on the Mac| O[Ollama<br/>Gemma or Qwen]
    S -->|public demo| G[Groq<br/>open model]
```

- The web page never talks to a model or the database directly, so keys and limits stay on the server.
- Changing the model is a setting, not new code. `app/llm.py` has one small function for each provider.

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
    C1 --> SV{Answered before?}
    SV -->|yes| OUT
    SV -->|no| R[Make a follow-up question complete]
    R --> I[Find the institution in the question]
    I --> T[Leave out lookalike rules<br/>of other institutions]
    T --> V[Search by meaning<br/>keep the best 5 chunks]
    V --> L{Model reads them<br/>and decides}
    L -->|NOT_FOUND| N[Say: I could not find this]
    L -->|ASK| A[Ask: which institution?]
    L -->|ANSWER| W[Write the answer<br/>with citations]
    W --> Z{Code checks:<br/>real citations?<br/>numbers in the cited text?}
    Z -->|yes| OUT[Show answer and sources]
    Z -->|no| F[Say: could not confirm<br/>show the paragraphs]
```

### One question, step by step

*"How often must an NBFC update the KYC of high-risk customers?"*

1. **Institution:** the question says "NBFC".
2. **Lookalikes:** there is an NBFC version of the KYC rule, so the three versions for banks are left out.
3. **Search** compares meaning. "update" also finds "periodic updation". Paragraph 42 of the NBFC rule is found.
4. **Model** should write "At least once every two years [1]".
5. **Check:** source 1 exists, and "2" is in its text ("two years"). The answer is shown.

**Not used:** word search (hybrid search). It made the results worse, see [phase 4](phase-4-better-search.md).

## 4. Measuring quality

```mermaid
flowchart LR
    T[78 questions<br/>with known answers] --> S1[Test the search<br/>right paragraph in the top 5?]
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
| Embedding | Ollama, outside Docker | Must fit the host's memory |

The Mac has 16 GB of memory and an answer model uses about 7 to 8 GB, so only one of the two answer models is loaded at a time.
