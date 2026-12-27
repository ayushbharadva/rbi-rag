-- Safe to run many times.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    rbi_id       integer PRIMARY KEY,
    title        text NOT NULL,          -- the full official title
    short        text NOT NULL,          -- the short name we show in citations
    topic        text NOT NULL,
    institution  text NOT NULL,          -- who must follow it, e.g. 'nbfc'
    applies_to   text NOT NULL,          -- the same, written for people
    issued_on    text,
    source_url   text NOT NULL,
    content_hash text NOT NULL,          -- changes when RBI changes the page
    ingested_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS chunks (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    rbi_id      integer NOT NULL REFERENCES documents ON DELETE CASCADE,
    style       text NOT NULL,           -- how the text was cut
    embed_model text NOT NULL,           -- which model made the embedding
    ordinal     integer NOT NULL,        -- position in the document
    chapter     text NOT NULL,
    heading     text NOT NULL,
    paras       text[] NOT NULL,         -- paragraph numbers inside this chunk
    text        text NOT NULL,           -- what people and the model read
    search_text text NOT NULL,           -- what gets searched (may include a label)
    hash        text NOT NULL,           -- of search_text, to skip work already done
    embedding   vector NOT NULL,
    words       tsvector GENERATED ALWAYS AS (to_tsvector('english', search_text)) STORED
);
CREATE INDEX IF NOT EXISTS chunks_words ON chunks USING gin (words);
CREATE INDEX IF NOT EXISTS chunks_index ON chunks (style, embed_model, rbi_id);
-- There is no vector index on purpose: see docs/decisions.md.
