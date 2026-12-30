from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, Field

from app.agent import Agent
from app.db import init_schema, make_pool
from app.llm import LLM, LLMError
from app.search import search


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=8000)


class Question(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    history: list[Message] = Field(default=[], max_length=20)


class Source(BaseModel):
    n: int
    title: str
    url: str


class Answer(BaseModel):
    answer: str
    sources: list[Source]
    tools: list[str]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = make_pool()
    init_schema(app.state.pool)
    app.state.agent = Agent(app.state.pool, LLM())
    yield
    app.state.pool.close()


app = FastAPI(title="Ассистент по документации FastAPI", lifespan=lifespan)


# Обработчики обычные, не async: база и модель вызываются синхронно, FastAPI уведёт их в пул потоков
@app.post("/ask")
def ask(body: Question, request: Request) -> Answer:
    try:
        return request.app.state.agent.ask(body.question, [m.model_dump() for m in body.history])
    except LLMError as e:
        raise HTTPException(502, str(e)) from e


@app.get("/search")
def find(request: Request, q: Annotated[str, Query(min_length=2, max_length=500)], limit: Annotated[int, Query(ge=1, le=20)] = 5):
    agent = request.app.state.agent
    try:
        return search(agent.pool, agent.llm, q, limit)
    except LLMError as e:
        raise HTTPException(502, str(e)) from e


@app.get("/health")
def health(request: Request):
    with request.app.state.pool.connection() as conn:
        return {"chunks": conn.execute("SELECT count(*) AS n FROM chunks").fetchone()["n"]}
