#!/usr/bin/env bash
# Install MERGE: build the single binary, create dirs, set up .env.
# Usage: ./scripts/install.sh [--no-build]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ "${1:-}" != "--no-build" ]]; then
  echo "→ building merge-server"
  if command -v go >/dev/null 2>&1; then
    go build -trimpath -o bin/merge-server ./cmd/merge-server
  else
    echo "  go not found on PATH; skipping build. Run 'make build' once Go is available."
  fi
fi

mkdir -p bin logs

if [[ ! -f .env ]]; then
  cp .env.example .env
  chmod 600 .env
  echo "→ wrote .env from .env.example (edit it to add API keys)"
fi

echo "✓ MERGE installed. Start with: ./bin/merge-server --addr :8080 --repo ."
