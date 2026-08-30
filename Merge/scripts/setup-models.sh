#!/usr/bin/env bash
# Pull default local models into Ollama.
# Adjust the list to taste; these match the spec's defaults.
set -euo pipefail

if ! command -v ollama >/dev/null 2>&1; then
  echo "ollama not found. Install from https://ollama.com" >&2
  exit 1
fi

MODELS=(
  "qwen2.5-coder:7b"
  "qwen2.5-coder:32b"
  "deepseek-coder-v2-lite"
  "nomic-embed-text"
)

for m in "${MODELS[@]}"; do
  echo "→ pulling $m"
  ollama pull "$m"
done

echo "✓ models ready. List with: ollama list"
