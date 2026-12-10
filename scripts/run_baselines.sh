#!/bin/zsh
# Local baselines (MLX, greedy). Resumable: re-running skips cases already in results/predictions_*.jsonl.
cd "$(dirname "$0")/.."
for job in "base awards" "base test" "base3shot awards" "base3shot test" "base test_hi"; do
  set -- ${=job}
  echo "=== $1 / $2  $(date '+%F %T')"
  .venv/bin/python scripts/09_eval.py run --system $1 --split $2 2>&1 | grep -v -i "warn\|fetching"
done
echo "=== done $(date '+%F %T')"
