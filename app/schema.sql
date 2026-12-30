CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS pages (
    path  text PRIMARY KEY,
    title text NOT NULL,
    body  text NOT NULL,
    hash  text NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id        bigserial PRIMARY KEY,
    path      text NOT NULL REFERENCES pages ON DELETE CASCADE,
    anchor    text NOT NULL,
    heading   text NOT NULL,
    body      text NOT NULL,
    embedding vector(EMBED_DIM) NOT NULL,
    tsv       tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('russian', heading), 'A') || to_tsvector('russian', body)
    ) STORED
);

CREATE INDEX IF NOT EXISTS chunks_tsv ON chunks USING gin (tsv);
CREATE INDEX IF NOT EXISTS chunks_path ON chunks (path)
