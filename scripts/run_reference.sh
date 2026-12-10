#!/bin/zsh
# Reference general LLM (hosted qwen3.5-397b via Adaption chat completions), zero-shot. Context only.
cd "$(dirname "$0")/.."
for split in awards test test_hi; do
  echo "=== reference / $split  $(date '+%F %T')"
  .venv/bin/python scripts/09_eval.py run --system reference --split $split 2>&1 | grep -v -i "warn"
done
echo "=== done $(date '+%F %T')"
