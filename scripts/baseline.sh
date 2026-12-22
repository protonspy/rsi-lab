#!/usr/bin/env bash
# Samples and scores a model on the evaluation sets.
# bash scripts/baseline.sh <run name> <model> [adapter]
set -euo pipefail
cd "$(dirname "$0")/.."
out=$HOME/runs/$1; mkdir -p "$out"
for set in ${SETS:-humaneval mbpp lcb}; do
  bash scripts/lab.sh python -m rsilab.generate --problems "$HOME/data/$set.jsonl" \
    --out "$out/$set.jsonl" --model "$2" ${3:+--adapter "$3"} --n "${N:-8}" --seed "${SEED:-0}" --temperature "${TEMP:-0.8}" \
    --max-seqs 256 > "$out/$set.log" 2>&1
  bash scripts/lab.sh python -m rsilab.evaluate --problems "$HOME/data/$set.jsonl" \
    --samples "$out/$set.jsonl"
done
