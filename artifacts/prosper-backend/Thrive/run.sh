#!/usr/bin/env bash
# Thrive — start/restart/stop the control plane.
# Loads BYOK LLM keys from Thrive/.env (see .env.example) or inherits env.
set -euo pipefail
cd "$(dirname "$0")"

PY="${PYTHON:-../venv/bin/python}"
[ -x "$PY" ] || PY=python3
PORT="${THRIVE_PORT:-8765}"
export THRIVE_DATA_DIR="${THRIVE_DATA_DIR:-$PWD/data}"
mkdir -p "$THRIVE_DATA_DIR"

case "${1:-start}" in
  stop)
    pkill -f "uvicorn.*thrive\.api" 2>/dev/null && echo "stopped" || echo "not running"
    ;;
  restart)
    "$0" stop || true
    sleep 1
    exec "$0" start
    ;;
  start|*)
    if curl -sf -m 2 "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
      echo "already running on :$PORT"
      exit 0
    fi
    # shellcheck disable=SC1091
    [ -f .env ] && set -a && . ./.env && set +a
    setsid nohup "$PY" -m uvicorn thrive.api.app:get_app --factory \
      --host "${THRIVE_HOST:-127.0.0.1}" --port "$PORT" \
      </dev/null >"$THRIVE_DATA_DIR/server.log" 2>&1 &
    for i in $(seq 1 30); do
      sleep 0.5
      if curl -sf -m 2 "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
        echo "thrive up on http://127.0.0.1:$PORT"
        echo "bootstrap token: \${THRIVE_BOOTSTRAP_ADMIN_TOKEN:-see $THRIVE_DATA_DIR/thrive.sqlite3 settings table}"
        exit 0
      fi
    done
    echo "failed to start — see $THRIVE_DATA_DIR/server.log" >&2
    tail -20 "$THRIVE_DATA_DIR/server.log" >&2 || true
    exit 1
    ;;
esac
