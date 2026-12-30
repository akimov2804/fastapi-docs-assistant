from pathlib import Path

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import settings

SCHEMA = Path(__file__).with_name("schema.sql")


def make_pool(url: str | None = None, max_size: int = 5) -> ConnectionPool:
    return ConnectionPool(
        url or settings.database_url,
        min_size=1,
        max_size=max_size,
        kwargs={"row_factory": dict_row},
        open=True,
    )


def init_schema(pool: ConnectionPool, dim: int | None = None) -> None:
    sql = SCHEMA.read_text("utf-8").replace("EMBED_DIM", str(int(dim or settings.embed_dim)))
    with pool.connection() as conn:
        for statement in sql.split(";"):
            if statement.strip():
                conn.execute(statement)
