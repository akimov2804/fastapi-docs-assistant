from app.ingest import ingest
from app.search import fuse, page_url, search, spread
from tests.conftest import FakeLLM


def test_russian_word_forms(pool, docs):
    rows = search(pool, FakeLLM(), "как отправлять письма после ответов", mode="text")
    assert rows[0]["path"] == "tutorial/background-tasks.md"


def test_hybrid_returns_link_to_section(pool, docs):
    rows = search(pool, FakeLLM(), "CORSMiddleware allow_origins")
    assert rows[0]["url"] == "https://fastapi.tiangolo.com/ru/tutorial/cors/#use-corsmiddleware"


def test_query_with_operators_and_stop_words(pool, docs):
    assert search(pool, FakeLLM(), "a' | & ! :* (", mode="text") == []
    assert search(pool, FakeLLM(), "и в на", mode="text") == []


def test_only_changed_pages_are_reindexed(pool, docs):
    llm = FakeLLM()
    (docs / "tutorial/cors.md").write_text("# CORS\n\nНовый текст", "utf-8")
    (docs / "tutorial/background-tasks.md").unlink()
    (docs / "index.md").write_text("# FastAPI\n\nПривет", "utf-8")
    assert ingest(pool, llm, docs) == {"updated": 2, "same": 0, "deleted": 1, "chunks": 2}
    assert ingest(pool, llm, docs) == {"updated": 0, "same": 2, "deleted": 0, "chunks": 0}
    assert llm.embedded == 2


def test_fuse_prefers_rows_found_by_both():
    a, b, c = ({"id": i} for i in "abc")
    assert fuse([a, b], [c, b])[0] == b


def test_page_url():
    assert page_url("index.md") == "https://fastapi.tiangolo.com/ru/"
    assert page_url("tutorial/dependencies/index.md") == "https://fastapi.tiangolo.com/ru/tutorial/dependencies/"


def test_spread_limits_one_page():
    rows = [{"path": p} for p in ("a", "a", "a", "b")]
    assert [r["path"] for r in spread(rows)] == ["a", "a", "b"]
