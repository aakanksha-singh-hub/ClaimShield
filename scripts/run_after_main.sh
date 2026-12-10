#!/bin/zsh
# Unattended chain after the main AutoScientist launch: wait -> download -> merge -> evaluate -> score.
RUN=$1
cd "$(dirname "$0")/.."
echo "=== wait $RUN $(date '+%F %T')"
.venv/bin/python scripts/08_autoscientist.py wait $RUN 2>&1 | grep -v -i warn | tail -40 || exit 1
[ -f checkpoints/$RUN/adapter/adapter_config.json ] || { echo "no adapter"; exit 1; }
while pgrep -f "system pilot" >/dev/null; do sleep 60; done      # free memory: pilot eval first
echo "=== merge $(date '+%F %T')"
.venv/bin/python scripts/08b_merge_adapter.py checkpoints/$RUN/adapter 2>&1 | grep -v -i warn | tail -5
for split in awards test test_hi; do
  echo "=== claimshield / $split $(date '+%F %T')"
  .venv/bin/python scripts/09_eval.py run --system claimshield --split $split --model checkpoints/$RUN/mlx 2>&1 | grep -v -i "warn\|fetching" | tail -3
done
echo "=== score $(date '+%F %T')"
.venv/bin/python scripts/09_eval.py score 2>&1 | grep -v -i warn | tail -30
echo "=== done $(date '+%F %T')"
