#!/bin/zsh
# Sequential eval queue (one MLX process at a time to avoid Metal OOM). Resumable.
cd "$(dirname "$0")/.."
RUN=0d583bb5-34af-42fd-9787-33873456291b
while pgrep -f "09_eval.py run" >/dev/null; do sleep 60; done
for job in "claimshield test" "claimshield test_hi" "base3shot test"; do
  set -- ${=job}
  echo "=== $1 / $2 $(date '+%F %T')"
  extra=(); [ $1 = claimshield ] && extra=(--model checkpoints/$RUN/mlx)
  for attempt in 1 2 3; do
    .venv/bin/python scripts/09_eval.py run --system $1 --split $2 $extra 2>&1 | grep -v -i "warn\|fetching" | tail -3
  done
done
echo "=== score $(date '+%F %T')"
.venv/bin/python scripts/09_eval.py score 2>&1 | tail -3
echo "=== done $(date '+%F %T')"
