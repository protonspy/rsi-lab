#!/usr/bin/env bash
# Runs a command inside the lab environment (WSL): bash scripts/lab.sh python -m rsilab.data lcb
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH=$HOME/venv/bin:$HOME/.local/bin:$PATH UV_PROJECT_ENVIRONMENT=$HOME/venv HF_HOME=$HOME/hf
export TOKENIZERS_PARALLELISM=false VLLM_LOGGING_LEVEL=${VLLM_LOGGING_LEVEL:-WARNING} VLLM_NO_USAGE_STATS=1
exec "$@"
