# FastAPI docs assistant

[На русском](README.ru.md)

Answers questions about FastAPI from its Russian documentation and links to the sections it used. RAG without LangChain: Postgres with pgvector, FastAPI and any model behind an OpenAI-compatible API.

## Running it

You need Docker and [Ollama](https://ollama.com).

```bash
ollama pull qwen3:8b && ollama pull bge-m3
cp .env.example .env
./scripts/fetch_docs.sh                                      # 128 pages into data/docs
docker compose up -d --build
docker compose exec app python -m app.ingest data/docs
curl localhost:8000/ask -H 'Content-Type: application/json' -d '{"question": "как настроить CORS?"}'
```

Swagger: http://localhost:8000/docs. For OpenAI or LiteLLM, change `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_API_KEY` and the model names in `.env`.

## How it works

- **Chunking** (`chunking.py`): by heading, long sections by paragraph. Code blocks are never cut. Each chunk keeps its section anchor, so links lead to the right place on the page.
- **Search** (`search.py`): full-text and vector, merged with RRF.
- **Assistant** (`agent.py`): the model calls search itself, can open a whole page or look up a package version on PyPI. Four steps at most. The API returns only the sources the model cited.
- **Ingest** (`ingest.py`): a second run re-embeds only the pages that changed.

## Search quality

`evals/questions.jsonl` has 35 questions on the topic, worded the way people ask rather than the way the docs are written, plus 4 unrelated ones.

| Full-text | hit@1 | hit@5 | MRR |
|---|---|---|---|
| `ts_rank_cd` | 0.34 | 0.43 | 0.39 |
| idf, at most 2 chunks per page | 0.29 | 0.54 | 0.37 |

I kept the second one: the model gets five chunks, so being in the top five matters more than being first. The set is small, 0.03 is a single question. Most of the remaining misses are synonyms (Russian «вебсокеты» against WebSocket in the docs), and that is what the vectors are for.

```bash
python -m evals.run              # text, vector, hybrid
python -m evals.run --answers    # complete answers
```

## What's missing

- Auth and rate limits. Don't expose it as is.
- Code samples that the docs include from separate files are not indexed.
- An HNSW index. There are about 1,200 chunks, an exact scan is fast enough.

## Tests

```bash
pip install -r requirements-dev.txt
TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/postgres pytest
```

The model is faked, the database is real. Tests drop the `pages` and `chunks` tables in the test database.

The FastAPI documentation is MIT licensed, © Sebastián Ramírez. It is not in this repository, the script downloads it.
