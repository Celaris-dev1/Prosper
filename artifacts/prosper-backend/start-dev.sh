#!/bin/sh
BACKEND_DIR="/home/runner/workspace/artifacts/prosper-backend"
AGENT_DIR="/home/runner/workspace/artifacts/prosper-agent"
SIDECAR_DIR="/home/runner/workspace/artifacts/prosper-sidecar"

cd "$BACKEND_DIR"

# ── env ─────────────────────────────────────────────────────────────────────
set -a
[ -f "$BACKEND_DIR/.env" ] && . "$BACKEND_DIR/.env"
set +a

# Override every path-sensitive var to the correct workspace location
export PROSPER_DATA_DIR="$BACKEND_DIR/data"
export PROSPER_UPLOAD_DIR="$BACKEND_DIR/data/uploads"
export PROSPER_WORKSPACE_DIR="$BACKEND_DIR/data"
export PROSPER_WORKSPACE="$BACKEND_DIR/data/conductor"
export PROSPER_SHARED_CONTRACTS_DIR="$BACKEND_DIR/data/shared_contracts"
export PROSPER_MEMORY_DIR="$BACKEND_DIR/data/memory"
export PROSPER_SKILLS_DB="$BACKEND_DIR/data/prosper_skills.jsonl"
export PROSPER_TERMINAL_LOG="$BACKEND_DIR/data/terminal.log"

# Chromium — hardcoded from installed nix package
export PUPPETEER_EXECUTABLE_PATH="/nix/store/qa9cnw4v5xkxyip6mb9kxqfq1z4x2dx1-chromium-138.0.7204.100/bin/chromium"
export PUPPETEER_SKIP_CHROMIUM_DOWNLOAD="true"

# ── data directories ─────────────────────────────────────────────────────────
mkdir -p \
  "$PROSPER_DATA_DIR" \
  "$PROSPER_UPLOAD_DIR" \
  "$PROSPER_WORKSPACE" \
  "$PROSPER_SHARED_CONTRACTS_DIR" \
  "$PROSPER_MEMORY_DIR" \
  "$PROSPER_DATA_DIR/staging" \
  "$PROSPER_DATA_DIR/rollback_snapshots" \
  "$PROSPER_DATA_DIR/llm_cache" \
  "$PROSPER_DATA_DIR/game_assets" \
  "$AGENT_DIR/sessions" \
  "$AGENT_DIR/downloads"

# ── Puter sidecar ────────────────────────────────────────────────────────────
echo "[start-dev.sh] Starting Puter sidecar on port ${PUTER_SIDECAR_PORT:-3099}..."
PORT="${PUTER_SIDECAR_PORT:-3099}" node "$SIDECAR_DIR/index.js" >> "$PROSPER_DATA_DIR/sidecar.log" 2>&1 &

# ── Agent ────────────────────────────────────────────────────────────────────
echo "[start-dev.sh] Starting Prosper agent on port 3001..."
PORT=3001 \
  AGENT_SESSIONS_DIR="$AGENT_DIR/sessions" \
  AGENT_DOWNLOADS_DIR="$AGENT_DIR/downloads" \
  node "$AGENT_DIR/index.js" >> "$PROSPER_DATA_DIR/agent.log" 2>&1 &

echo "[start-dev.sh] Waiting for background services..."
sleep 2

# ── FastAPI ──────────────────────────────────────────────────────────────────
echo "[start-dev.sh] Starting FastAPI on port ${PORT:-8000}..."
exec python3 -m uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}" --reload
