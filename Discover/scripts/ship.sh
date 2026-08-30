#!/usr/bin/env bash
# discovery ship script — deps, build, launch.
# usage: ./scripts/ship.sh [--force]
set -euo pipefail
cd "$(dirname "$0")/.."

FORCE="${1:-}"
log() { printf '\033[38;5;208m▸\033[0m %s\n' "$1"; }
ok()  { printf '\033[32m✓\033[0m %s\n' "$1"; }

# ---- 0. cloudflare quick tunnel (cloud MCP) -----------------------------------
# Ensure a trycloudflare tunnel to :3001/mcp exists on every start/restart.
# Reuses a healthy running tunnel so the public MCP URL stays stable; launches
# a fresh one only when cloudflared is not already up.
TUNNEL_LOG="logs/cloudflared.log"
tunnel_url() {
  grep -oE "https://[a-z0-9-]+\.trycloudflare\.com" "$TUNNEL_LOG" 2>/dev/null | head -1 || true
}

ensure_tunnel() {
  mkdir -p logs
  if ! command -v cloudflared >/dev/null 2>&1; then
    echo "⚠ cloudflared not installed — cloud MCP tunnel skipped" >&2
    return 0
  fi
  if pgrep -x cloudflared >/dev/null 2>&1; then
    URL=$(tunnel_url)
    if [ -n "$URL" ]; then
      ok "reusing tunnel → ${URL}/mcp"
    else
      ok "cloudflared already running (URL in $TUNNEL_LOG)"
    fi
    return 0
  fi
  log "starting cloudflare quick tunnel → :3001/mcp…"
  setsid bash -c "exec cloudflared tunnel --url http://localhost:3001 --no-autoupdate > $TUNNEL_LOG 2>&1" < /dev/null &
  URL=""
  for i in $(seq 1 15); do
    URL=$(tunnel_url)
    if [ -n "$URL" ]; then
      break
    fi
    sleep 1
  done
  if [ -n "$URL" ]; then
    ok "MCP tunnel → ${URL}/mcp"
  else
    echo "⚠ tunnel launching (not ready yet) — check $TUNNEL_LOG" >&2
  fi
}

ensure_tunnel

# ---- 1. already running? ------------------------------------------------------
if curl -s --max-time 2 http://localhost:3001/health | grep -q '"ok":true'; then
  if [ "$FORCE" = "--force" ]; then
    log "--force: restarting discovery…"
    pkill -xf "node dist/index.js" 2>/dev/null || true
    sleep 1
  else
    ok "discovery already running at http://localhost:3001"
    exit 0
  fi
fi

# ---- 1. dependencies ----------------------------------------------------------
compose() { docker compose "$@" 2>/dev/null || docker-compose "$@"; }

# Ensure service images are present (pulls on first run / fresh machines; no-op
# when already installed) so `npm run ship` really is one-shot.
ensure_image() {
  if ! docker image inspect "$1" >/dev/null 2>&1; then
    log "pulling $1…"
    docker pull "$1" || echo "⚠ failed to pull $1 — check network/docker" >&2
  fi
}
ensure_image redis:7-alpine
ensure_image qdrant/qdrant:latest
ensure_image searxng/searxng:latest
ok "images"

if ! (redis-cli ping 2>/dev/null | grep -q PONG); then
  log "starting redis (docker compose)…"
  compose up -d redis
  until redis-cli ping 2>/dev/null | grep -q PONG; do sleep 1; done
fi
ok "redis"

if ! curl -s --max-time 2 http://localhost:6333/collections >/dev/null 2>&1; then
  log "starting qdrant (docker compose)…"
  compose up -d qdrant
  until curl -s --max-time 2 http://localhost:6333/collections >/dev/null 2>&1; do sleep 1; done
fi
ok "qdrant"

if ! curl -s --max-time 3 "http://localhost:8888/search?q=test&format=json" >/dev/null 2>&1; then
  log "starting searxng (docker compose)…"
  compose up -d searxng
  sleep 4
fi
ok "searxng"

# ---- 2. deps + build ----------------------------------------------------------
# Install/refresh deps whenever they're missing or the manifest changed, so a
# fresh clone or a pulled update always works with a single `npm run ship`.
if [ ! -d node_modules ] || [ package.json -nt node_modules ] || [ package-lock.json -nt node_modules ]; then
  log "npm install…"
  npm install --no-audit --no-fund
fi

if [ ! -f .env ] && [ -f .env.example ]; then
  log "no .env found — copying .env.example → .env (edit it to add keys)"
  cp .env.example .env
fi

if [ ! -f dist/index.js ] || [ -n "$(find src -name '*.ts' -newer dist/index.js 2>/dev/null | head -1)" ]; then
  log "building…"
  npm run build
fi
ok "build"

# ---- 3. launch ----------------------------------------------------------------
log "launching discovery on :3001…"
if [ -t 1 ]; then
  exec node dist/index.js
else
  mkdir -p logs
  setsid nohup node dist/index.js >> logs/discovery.log 2>&1 < /dev/null &
  for i in $(seq 1 20); do
    if curl -s --max-time 2 http://localhost:3001/health | grep -q '"ok":true'; then
      URL=$(tunnel_url)
      ok "discovery ready → http://localhost:3001 (UI) · ws://localhost:3001 (stream)"
      if [ -n "$URL" ]; then
        ok "cloud MCP → ${URL}/mcp"
      fi
      exit 0
    fi
    sleep 1
  done
  echo "✗ failed to start — check logs/discovery.log" >&2
  exit 1
fi
