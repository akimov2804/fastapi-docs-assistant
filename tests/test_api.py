import httpx
from fastapi.testclient import TestClient

from app import main
from app.agent import Agent
from app.llm import LLM
from tests.conftest import FakeLLM


def client(pool, llm):
    # lifespan is skipped, it would connect to the real database
    main.app.state.pool, main.app.state.agent = pool, Agent(pool, llm)
    return TestClient(main.app)


def test_ask(pool, docs):
    c = client(pool, FakeLLM({"content": "Это не про FastAPI."}))
    r = c.post("/ask", json={"question": "какая погода", "history": [{"role": "user", "content": "привет"}]})
    assert r.json() == {"answer": "Это не про FastAPI.", "sources": [], "tools": []}


def test_system_role_in_history_is_rejected(pool):
    r = client(pool, FakeLLM()).post("/ask", json={"question": "hi", "history": [{"role": "system", "content": "x"}]})
    assert r.status_code == 422


def test_model_error_is_502(pool):
    llm = LLM(httpx.MockTransport(lambda r: httpx.Response(500)))
    assert client(pool, llm).post("/ask", json={"question": "привет"}).status_code == 502
