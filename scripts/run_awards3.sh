#!/bin/zsh
# Sequential local evals on the third award set (one MLX process at a time). Resumable.
cd "$(dirname "$0")/.."
V1=0d583bb5-34af-42fd-9787-33873456291b; V2=100984a4-f12b-4742-8082-deeb60cd1deb
for job in "followup $V2" "claimshield $V1" "base -" "base3shot -"; do
  set -- ${=job}; extra=(); [ $2 != - ] && extra=(--model checkpoints/$2/mlx)
  echo "=== $1 / awards3 $(date '+%F %T')"
  for attempt in 1 2 3; do .venv/bin/python scripts/09_eval.py run --system $1 --split awards3 $extra 2>&1 | tail -2; done
done
.venv/bin/python scripts/09_eval.py score 2>&1 | tail -2
echo "=== done $(date '+%F %T')"
