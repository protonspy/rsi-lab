#!/usr/bin/env bash
# One GPU, one job at a time. Drop scripts in ~/queue; they run in name order.
# Start once: bash scripts/queue.sh   Add a job: echo '<command>' > ~/queue/20_name.job
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p ~/queue/done ~/queue/failed ~/queue/log
exec 9> ~/queue/.lock; flock -n 9 || { echo "queue already running"; exit 1; }
while [ ! -f ~/queue/STOP ]; do
  job=$(ls ~/queue/*.job 2>/dev/null | head -1)
  if [ -z "$job" ]; then sleep 5; continue; fi
  name=$(basename "$job" .job); start=$(date +%s)
  mv "$job" ~/queue/running
  if bash scripts/lab.sh bash -eo pipefail ~/queue/running > ~/queue/log/"$name".log 2>&1
  then where=done; else where=failed; fi
  mv ~/queue/running ~/queue/$where/"$name".job
  echo "$(date +%H:%M) $where $name $(( ($(date +%s) - start) / 60 )) min" >> ~/queue/history
done
