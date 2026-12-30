import httpx

from app.agent import Agent
from app.config import settings
from tests.conftest import FakeLLM, call


def test_only_cited_sources_are_returned(pool, docs):
    llm = FakeLLM(call("search_docs", '{"query": "CORS"}'), {"content": "Добавьте CORSMiddleware [1]."})
    r = Agent(pool, llm).ask("как настроить cors")
    assert r["tools"] == ["search_docs"]
    assert [s["n"] for s in r["sources"]] == [1]
    assert "/tutorial/cors/" in r["sources"][0]["url"]


def test_bad_arguments_go_back_to_model(pool, docs):
    llm = FakeLLM(call("search_docs", "{oops"), call("rm_rf", "{}"), {"content": "Не знаю"})
    assert Agent(pool, llm).ask("вопрос")["answer"] == "Не знаю"
    messages = llm.requests[-1][0]
    assert messages[-3]["content"].startswith("Неверные аргументы")
    assert messages[-1]["content"] == "Нет инструмента rm_rf"


def test_loop_is_limited(pool, docs):
    llm = FakeLLM(*[call("search_docs", '{"query": "CORS"}')] * settings.max_steps, {"content": "Хватит [1]"})
    assert Agent(pool, llm).ask("вопрос")["answer"] == "Хватит [1]"
    assert llm.requests[-1][1] is None


def test_thinking_is_removed(pool):
    llm = FakeLLM({"content": "<think>хм\nхм</think>\nПривет"})
    assert Agent(pool, llm).ask("привет")["answer"] == "Привет"


def test_package_version(pool):
    def pypi(request):
        assert request.url.path == "/pypi/fastapi/json"
        return httpx.Response(200, json={"info": {"name": "fastapi", "version": "1.2.3", "requires_python": ">=3.10"}})

    agent = Agent(pool, FakeLLM(), httpx.Client(base_url="https://pypi.org", transport=httpx.MockTransport(pypi)))
    assert agent.package_version("fastapi") == "fastapi 1.2.3, Python >=3.10"
    assert agent.package_version("../../etc") == "Неверное имя пакета"
