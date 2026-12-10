#!/bin/zsh
# Queue 2: blind award set (awards2) before the remaining base3shot synthetic run. One MLX process at a time.
cd "$(dirname "$0")/.."
RUN=0d583bb5-34af-42fd-9787-33873456291b
# let queue 1 finish claimshield test + test_hi, then stop it before base3shot test
while true; do
  n=$(wc -l < results/predictions_claimshield_test_hi.jsonl 2>/dev/null || echo 0)
  t=$(wc -l < results/predictions_claimshield_test.jsonl 2>/dev/null || echo 0)
  [ "$n" -ge 100 ] && [ "$t" -ge 200 ] && break
  sleep 60
done
pkill -f run_queue.sh; sleep 5; pkill -f "system base3shot"; sleep 20
while pgrep -f "09_eval.py run" >/dev/null; do sleep 30; done
for job in "claimshield awards2" "base awards2" "base3shot awards2"; do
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
