#!/usr/bin/env bash
# Downloads the Russian FastAPI docs (MIT) into data/docs.
# The commit is pinned to keep the scores on evals/questions.jsonl comparable.
set -euo pipefail
cd "$(dirname "$0")/.."
COMMIT=${1:-0a3e1fb457630be2825290c25cb681d915560c32}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git -C "$tmp" init -q
git -C "$tmp" remote add origin https://github.com/fastapi/fastapi.git
git -C "$tmp" sparse-checkout set docs/ru/docs
git -C "$tmp" fetch -q --depth 1 --filter=blob:none origin "$COMMIT"
git -C "$tmp" checkout -q FETCH_HEAD
mkdir -p data
rm -rf data/docs
cp -r "$tmp/docs/ru/docs" data/docs
echo "Pages: $(find data/docs -name '*.md' | wc -l)"
