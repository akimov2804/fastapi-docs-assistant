"""Оценка поиска и ответов на evals/questions.jsonl.

python -m evals.run                  поиск: text, vector, hybrid
python -m evals.run --modes text     только полнотекст, модель не нужна
python -m evals.run --answers        ответы ассистента целиком, нужна чат-модель
"""

import argparse
import json
from pathlib import Path

from app.agent import Agent
from app.db import make_pool
from app.llm import LLM
from app.search import page_url, search

QUESTIONS = Path(__file__).with_name("questions.jsonl")


def retrieval(pool, llm, items, mode, verbose):
    first, ranks = 0, []
    for item in items:
        pages = [r["path"] for r in search(pool, llm, item["q"], 5, mode)]
        rank = next((n for n, p in enumerate(pages, 1) if p in item["pages"]), 0)
        ranks.append(rank)
        first += rank == 1
        if verbose and not rank:
            print(f"  мимо: {item['q']} -> {pages[:3]}")
    n = len(items)
    hit, mrr = sum(r > 0 for r in ranks) / n, sum(1 / r for r in ranks if r) / n
    print(f"{mode:7} hit@1 {first / n:.2f}  hit@5 {hit:.2f}  MRR {mrr:.2f}")


def answers(pool, llm, items, verbose):
    """По теме: среди источников есть нужная страница. Не по теме: источников нет."""
    agent, right, refused = Agent(pool, llm), 0, 0
    for item in items:
        urls = {s["url"].split("#")[0] for s in agent.ask(item["q"])["sources"]}
        ok = bool(urls & {page_url(p) for p in item["pages"]}) if item["pages"] else not urls
        right += ok and bool(item["pages"])
        refused += ok and not item["pages"]
        if verbose and not ok:
            print(f"  мимо: {item['q']} -> {sorted(urls)}")
    on_topic = sum(bool(i["pages"]) for i in items)
    print(f"нужная страница в источниках: {right} из {on_topic}, отказ не по теме: {refused} из {len(items) - on_topic}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--modes", nargs="+", default=["text", "vector", "hybrid"], choices=["text", "vector", "hybrid"])
    p.add_argument("--answers", action="store_true")
    p.add_argument("-v", action="store_true", help="показать промахи")
    args = p.parse_args()
    items = [json.loads(line) for line in QUESTIONS.read_text("utf-8").splitlines()]
    pool, llm = make_pool(max_size=1), LLM()
    if args.answers:
        answers(pool, llm, items, args.v)
    else:
        for mode in args.modes:
            retrieval(pool, llm, [i for i in items if i["pages"]], mode, args.v)
    pool.close()
