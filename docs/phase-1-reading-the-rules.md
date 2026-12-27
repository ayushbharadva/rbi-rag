# Phase 1: Reading the RBI rules

**Goal:** turn 19 web pages into clean, searchable pieces of text.

```
data/raw/13141.html ──> app/parse.py ──> app/chunk.py ──> app/embed.py ──> Postgres
   saved page           paragraphs        chunks           embeddings
                        with numbers
```

## Step 1: Save the pages once
19 pages, one per second, saved in `data/raw/`. The project never needs RBI's website again, so results are repeatable and we do not bother their server.

## Step 2: Read the structure (`app/parse.py`)
RBI pages are flat: headings and paragraphs just follow each other. The reader walks from top to bottom and remembers where it is.

What it takes care of:

| Problem on the page | What we do |
| --- | --- |
| The covering letter has its own "2." and "3." | Skip everything before the real rule starts |
| Some rules use letters: `F(a)` | Use letters when a rule has no numbers |
| "(a)" is drawn by the browser and is not in the text | Work it out from the list and write it in |
| Appendices start again at 1 | Put the appendix name in front: `Annexure 2 / 1` |
| Tables with merged cells | Repeat the merged value in every row |

**How we know it is right:** tests check that no paragraph number is missing or double in all 19 rules, and that every long paragraph on the page is in our result.

## Step 3: Cut into chunks (`app/chunk.py`)
A chunk is the piece of text that search returns. We built three styles to compare them:

| Style | How | Example of the start of a chunk |
| --- | --- | --- |
| `fixed` | Every 2,000 characters | `...ligence. 42. Updation / Periodic...` |
| `para` | Along paragraph borders | `Updation / Periodic Updation of KYC` |
| `para_label` | The same, plus a label | `RBI KYC Directions for NBFCs \| Chapter VI \| para 42 \| ...` |

The label is only used for searching. People see the original text.

## Step 4: Store them (`app/ingest.py`)
- Each chunk is saved with a hash (a fingerprint of its text). If the fingerprint is known, the embedding is reused.
- The first run made 1,628 embeddings in 59 seconds. A second run of an index takes under a second and embeds nothing.
- Each document is saved in one transaction. If the program crashes, the old version stays complete.

```bash
uv run python -m app.ingest
```
