"""Load the docs into the database: python -m app.ingest data/docs"""

import hashlib
import sys
from pathlib import Path

from psycopg_pool import ConnectionPool

from app.chunking import split_page
from app.config import settings
from app.db import init_schema, make_pool
from app.llm import LLM
from app.search import vector

SKIP = {"_llm-test.md", "agent-banner.md", "translation-banner.md"}
BATCH = 32


def ingest(pool: ConnectionPool, llm: LLM, root: Path) -> dict:
    files = {p.relative_to(root).as_posix(): p for p in sorted(root.rglob("*.md")) if p.name not in SKIP}
    if not files:
        raise SystemExit(f"No .md files in {root}")
    with pool.connection() as conn:
        known = {r["path"]: r["hash"] for r in conn.execute("SELECT path, hash FROM pages")}
    stats = {"updated": 0, "same": 0, "deleted": 0, "chunks": 0}

    for path, file in files.items():
        text = file.read_text("utf-8")
        # the model is part of the hash: old vectors are useless after switching it
        digest = hashlib.sha256(f"{settings.embed_model}\n{text}".encode()).hexdigest()
        if known.get(path) == digest:
            stats["same"] += 1
            continue
        title, chunks = split_page(text)
        inputs = [f"{c.heading}\n\n{c.body}" for c in chunks]
        vectors = [v for i in range(0, len(inputs), BATCH) for v in llm.embed(inputs[i : i + BATCH])]
        with pool.connection() as conn:
            conn.execute("DELETE FROM pages WHERE path = %s", (path,))
            conn.execute("INSERT INTO pages VALUES (%s, %s, %s, %s)", (path, title, text, digest))
            for c, v in zip(chunks, vectors, strict=True):
                conn.execute(
                    "INSERT INTO chunks (path, anchor, heading, body, embedding) VALUES (%s, %s, %s, %s, %s::vector)",
                    (path, c.anchor, c.heading, c.body, vector(v)),
                )
        stats["updated"] += 1
        stats["chunks"] += len(chunks)

    gone = [p for p in known if p not in files]
    if gone:
        with pool.connection() as conn:
            conn.execute("DELETE FROM pages WHERE path = ANY(%s)", (gone,))
    stats["deleted"] = len(gone)
    return stats


if __name__ == "__main__":
    pool = make_pool()
    init_schema(pool)
    print(ingest(pool, LLM(), Path(sys.argv[1] if len(sys.argv) > 1 else "data/docs")))
    pool.close()
