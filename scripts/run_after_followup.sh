#!/bin/zsh
# Follow-up run chain: wait -> download -> (wait for local eval queues) -> merge -> evaluate -> score.
RUN=$1
cd "$(dirname "$0")/.."
echo "=== wait $RUN $(date '+%F %T')"
.venv/bin/python scripts/08_autoscientist.py wait $RUN 2>&1 | grep -v -i warn | tail -40
[ -f checkpoints/$RUN/adapter/adapter_config.json ] || { echo "no adapter"; exit 1; }
while pgrep -f "run_queue" >/dev/null || pgrep -f "09_eval.py run" >/dev/null; do sleep 60; done   # one MLX job at a time
echo "=== merge $(date '+%F %T')"
.venv/bin/python scripts/08b_merge_adapter.py checkpoints/$RUN/adapter 2>&1 | grep -v -i warn | tail -5
for split in awards2 awards test test_hi; do
  echo "=== followup / $split $(date '+%F %T')"
  for attempt in 1 2 3; do
    .venv/bin/python scripts/09_eval.py run --system followup --split $split --model checkpoints/$RUN/mlx 2>&1 | grep -v -i "warn\|fetching" | tail -2
  done
done
echo "=== base3shot / test $(date '+%F %T')"
for attempt in 1 2 3; do .venv/bin/python scripts/09_eval.py run --system base3shot --split test 2>&1 | grep -v -i "warn\|fetching" | tail -2; done
echo "=== score $(date '+%F %T')"
.venv/bin/python scripts/09_eval.py score 2>&1 | grep -v -i warn | tail -5
echo "=== done $(date '+%F %T')"
