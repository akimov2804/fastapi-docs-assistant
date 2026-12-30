import httpx

from app.config import settings


class LLMError(Exception):
    pass


class LLM:
    """Клиент к любому серверу с протоколом OpenAI."""

    def __init__(self, transport: httpx.BaseTransport | None = None):
        headers = {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {}
        self.http = httpx.Client(base_url=settings.base_url, headers=headers, timeout=settings.llm_timeout, transport=transport)

    def _post(self, path: str, body: dict) -> dict:
        try:
            r = self.http.post(path, json=body)
            r.raise_for_status()
            return r.json()
        except httpx.HTTPStatusError as e:
            raise LLMError(f"{settings.llm_provider}: HTTP {e.response.status_code}") from e
        except (httpx.HTTPError, ValueError) as e:
            raise LLMError(f"{settings.llm_provider}: {type(e).__name__}") from e

    def embed(self, texts: list[str]) -> list[list[float]]:
        data = self._post("/embeddings", {"model": settings.embed_model, "input": texts})["data"]
        return [x["embedding"] for x in sorted(data, key=lambda x: x["index"])]

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        body = {"model": settings.chat_model, "messages": messages, "temperature": 0.1}
        if tools:
            body["tools"] = tools
        return self._post("/chat/completions", body)["choices"][0]["message"]
