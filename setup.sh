#!/usr/bin/env bash

# Prosper test harness setup script
#   - Creates required .env and directories
#   - Starts Postgres & Redis via Docker if available
#   - Installs Python deps
#   - Launches sidecar, agent, backend, and UI in background
#   - Verifies that all services are alive

set -euo pipefail

# ----- 1. Check for Docker --------------------------------------------
if command -v docker &>/dev/null; then
  USE_DOCKER=true
  echo "Docker found – containers will be started";
else
  USE_DOCKER=false
  echo "Docker not found – skipping container startup";
fi

# ----- 2. Create .env ---------------------------------------
cat > .env <<'EOF'
DATABASE_URL=postgresql://prosper:prosper_dev@localhost:5432/prosper
REDIS_URL=redis://localhost:6379
PROSPER_ENV=development
PROSPER_DEV_MODE=true
LOG_LEVEL=DEBUG
DEEPSEEK_API_KEY=your_key_here
FIREWORKS_API_KEY=your_key_here
GEMMA_MODEL=accounts/fireworks/models/gemma2-9b-it
FIREWORKS_SIDECAR_PORT=3099
PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium
PUPPETEER_SKIP_CHROMIUM_DOWNLOAD=true
EOF

# ----- 3. Create required directories ------------------------
mkdir -p data data/uploads data/conductor data/shared_contracts data/memory data/staging data/rollback_snapshots data/llm_cache data/game_assets agent/sessions agent/downloads

# ----- 4. Start Docker containers if available -------------
if [ "$USE_DOCKER" = true ]; then
  echo "Starting Postgres container…"
  docker run -d --name prosper-postgres \
    -e POSTGRES_DB=prosper -e POSTGRES_USER=prosper -e POSTGRES_PASSWORD=prosper_dev \
    -p 5432:5432 postgres:15-alpine || true
  echo "Starting Redis container…"
  docker run -d --name prosper-redis \
    -p 6379:6379 redis:7-alpine redis-server --appendonly yes || true
  echo "Waiting for containers to be ready…"
  sleep 5
  docker exec prosper-postgres pg_isready -U prosper || { echo "Postgres not ready"; exit 1; }
  docker exec prosper-redis redis-cli ping || { echo "Redis not ready"; exit 1; }
fi

# ----- 5. Install Python dependencies -----------------------
pip install -r requirements.txt --break-system-packages || {
  echo "Some packages failed to install – continuing»
}

# ----- 6. Start services -------------------------------------
# Sidecar
PORT=3099 node agent/fireworks-sidecar.js > data/sidecar.log 2>&1 &
SIDECAR_PID=$!
echo "Sidecar PID: $SIDECAR_PID"

# Agent
PORT=3001 \
  AGENT_SESSIONS_DIR=$(pwd)/agent/sessions \
  AGENT_DOWNLOADS_DIR=$(pwd)/agent/downloads \
  node agent/index.js > data/agent.log 2>&1 &
AGENT_PID=$!
echo "Agent PID: $AGENT_PID"

sleep 3

# Backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload > data/backend.log 2>&1 &
BACKEND_PID=$!
echo "Backend PID: $BACKEND_PID"

sleep 5

# UI
cd prosper-ui-src/artifacts/prosper-ui && pnpm install
cd -
pnpm dev > ../../../data/ui.log 2>&1 &
UI_PID=$!
echo "UI PID: $UI_PID"

# ----- 7. Verify health -------------------------------------
echo "Verifying services…"
if curl -sf http://localhost:8000/health; then echo "Backend OK"; else echo "Backend DEAD"; fi
if curl -sf http://localhost:3001/health; then echo "Agent OK"; else echo "Agent DEAD"; fi
if curl -sf http://localhost:3099/health; then echo "Sidecar OK"; else echo "Sidecar DEAD"; fi
if curl -sf http://localhost:5173; then echo "UI OK"; else echo "UI DEAD"; fi
redis-cli ping && echo "Redis OK" || echo "Redis DEAD"
pg_isready -h localhost -p 5432 && echo "Postgres OK" || echo "Postgres DEAD"

# The script can be extended to run phases 1‑24 as needed.

# End of setup script
