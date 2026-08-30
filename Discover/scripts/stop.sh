#!/usr/bin/env bash
# stop discovery + optionally deps: ./scripts/stop.sh --all
set -euo pipefail
cd "$(dirname "$0")/.."

pkill -xf "node dist/index.js" 2>/dev/null && echo "✓ discovery stopped" || echo "• discovery not running"

if [ "${1:-}" = "--all" ]; then
  docker compose stop 2>/dev/null || docker-compose stop 2>/dev/null || true
  echo "✓ docker services stopped (redis, qdrant, searxng)"
fi
