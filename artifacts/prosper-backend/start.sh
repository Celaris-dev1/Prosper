#!/bin/sh
# start.sh — Prosper unified entrypoint (HF Spaces / any single-container host)
#
# Runs all in-process services inside one container:
#   - puter-sidecar (LLM proxy)      -> background
#   - browser agent (Puppeteer)      -> background
#   - FastAPI backend (prosper-api)  -> foreground (keeps container alive)
#
# Postgres and Redis are NOT started here — this app expects them to be
# externally hosted (e.g. Neon/Supabase for Postgres, Upstash for Redis)
# and reachable via DATABASE_URL / CELERY_BROKER_URL in the environment.
#
# Replaces the old Replit-specific start.sh, which hardcoded
# /home/runner/workspace and a Nix store Chromium path — neither exists
# outside Replit.

set -e

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APP_DIR"

# Load .env if present (HF Spaces secrets are injected as real env vars,
# so this is a no-op there, but keeps local/dev runs working too)
set -a
[ -f .env ] && . ./.env
set +a

mkdir -p data data/uploads data/conductor data/shared_contracts data/memory

# Puppeteer should use the system Chromium installed via apt in the
# Dockerfile, not a Nix store path. PUPPETEER_EXECUTABLE_PATH is set
# as an ENV in the Dockerfile itself; only override here if unset.
export PUPPETEER_EXECUTABLE_PATH="${PUPPETEER_EXECUTABLE_PATH:-/usr/bin/chromium}"

echo "[start.sh] Starting puter-sidecar on port ${PUTER_SIDECAR_PORT:-3099}..."
node "$APP_DIR/agent/puter-sidecar.js" &

echo "[start.sh] Starting browser agent on port 3001..."
PORT=3001 \
  AGENT_SESSIONS_DIR="$APP_DIR/agent/sessions" \
  AGENT_DOWNLOADS_DIR="$APP_DIR/agent/downloads" \
  node "$APP_DIR/agent/index.js" &

# Give background services a moment to bind their ports
sleep 1

# HF Spaces (Docker SDK) expects the app to listen on the port given by
# $PORT, conventionally 7860. Falls back to 8000 for non-HF hosts.
echo "[start.sh] Starting FastAPI backend on port ${PORT:-7860}..."
exec python -m uvicorn main:app --host 0.0.0.0 --port "${PORT:-7860}"
