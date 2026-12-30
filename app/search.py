from psycopg_pool import ConnectionPool

from app.config import settings
from app.llm import LLM

SITE = "https://fastapi.tiangolo.com/ru/"
FIELDS = "id, path, anchor, heading, body"

# Words are joined with OR: questions always have extra ones, AND finds almost nothing.
# ts_rank ignores how rare a word is, so "request" would weigh as much as "cookie".
# Hence the rank of each word is multiplied by its idf, as in BM25.
TEXT_SQL = f"""
WITH words AS (
    SELECT quote_literal(lexeme)::tsquery AS word
    FROM unnest(to_tsvector('russian', %(q)s))
), weighted AS (
    SELECT word, ln(1 + (SELECT count(*) FROM chunks) / (1.0 + (SELECT count(*) FROM chunks WHERE tsv @@ word))) AS idf
    FROM words
), scored AS (
    SELECT c.id, sum(idf * ts_rank(tsv, word, 1)) AS score
    FROM weighted JOIN chunks c ON c.tsv @@ word
    GROUP BY c.id
)
SELECT {FIELDS} FROM scored JOIN chunks USING (id)
ORDER BY score DESC, id
LIMIT %(n)s
"""

# No HNSW: with about a thousand chunks an exact scan is fast enough and loses no recall
VECTOR_SQL = f"SELECT {FIELDS} FROM chunks ORDER BY embedding <=> %(v)s::vector, id LIMIT %(n)s"


def vector(values: list[float]) -> str:
    return "[" + ",".join(map(str, values)) + "]"


def fuse(*rankings: list[dict], k: int = 60) -> list[dict]:
    """Reciprocal rank fusion. Text scores and cosine use different scales, so we combine positions."""
    score, rows = {}, {}
    for ranking in rankings:
        for place, row in enumerate(ranking, 1):
            rows[row["id"]] = row
            score[row["id"]] = score.get(row["id"], 0) + 1 / (k + place)
    return [rows[i] for i in sorted(score, key=score.get, reverse=True)]


def spread(rows: list[dict], per_page: int = 2) -> list[dict]:
    """At most two chunks per page, otherwise one long page takes all the results."""
    seen, out = {}, []
    for r in rows:
        seen[r["path"]] = seen.get(r["path"], 0) + 1
        if seen[r["path"]] <= per_page:
            out.append(r)
    return out


def page_url(path: str, anchor: str = "") -> str:
    slug = path.removesuffix(".md").removesuffix("index").strip("/")
    return SITE + (f"{slug}/" if slug else "") + (f"#{anchor}" if anchor else "")


def search(pool: ConnectionPool, llm: LLM, query: str, limit: int | None = None, mode: str = "hybrid") -> list[dict]:
    limit, pull = limit or settings.top_k, 30
    embedding = vector(llm.embed([query])[0]) if mode != "text" else None
    found = []
    with pool.connection() as conn:
        if mode != "vector":
            found.append(conn.execute(TEXT_SQL, {"q": query, "n": pull}).fetchall())
        if embedding:
            found.append(conn.execute(VECTOR_SQL, {"v": embedding, "n": pull}).fetchall())
    return [{**r, "url": page_url(r["path"], r["anchor"])} for r in spread(fuse(*found))[:limit]]
