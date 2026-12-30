import hashlib
import os
import re

import pytest

from app.db import init_schema, make_pool
from app.ingest import ingest

DIM = 64
PAGES = {
    "tutorial/cors.md": """# CORS { #cors }

Источник - это протокол, домен и порт.

## Используйте `CORSMiddleware` { #use-corsmiddleware }

Импортируйте `CORSMiddleware` и передайте список разрешённых источников в `allow_origins`.
""",
    "tutorial/background-tasks.md": """# Фоновые задачи { #background-tasks }

Фоновая задача выполняется после отправки ответа. Подходит для отправки писем.
""",
}


class FakeLLM:
    """Stands in for the model: vectors from word hashes and canned replies."""

    def __init__(self, *replies):
        self.replies, self.requests, self.embedded = list(replies), [], 0

    def embed(self, texts):
        self.embedded += len(texts)
        out = []
        for text in texts:
            v = [0.01] * DIM
            for word in re.findall(r"\w+", text.lower()):
                v[int(hashlib.md5(word[:5].encode()).hexdigest(), 16) % DIM] += 1
            out.append(v)
        return out

    def chat(self, messages, tools=None):
        self.requests.append((list(messages), tools))
        return self.replies.pop(0)


def call(name, arguments, id="c1"):
    return {"content": None, "tool_calls": [{"id": id, "type": "function", "function": {"name": name, "arguments": arguments}}]}


@pytest.fixture(scope="session")
def pool():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    p = make_pool(url, max_size=1)
    with p.connection() as conn:
        conn.execute("DROP TABLE IF EXISTS chunks, pages")
    init_schema(p, DIM)
    yield p
    p.close()


@pytest.fixture
def docs(pool, tmp_path):
    with pool.connection() as conn:
        conn.execute("DELETE FROM pages")
    for path, text in PAGES.items():
        file = tmp_path / path
        file.parent.mkdir(exist_ok=True)
        file.write_text(text, "utf-8")
    ingest(pool, FakeLLM(), tmp_path)
    return tmp_path
