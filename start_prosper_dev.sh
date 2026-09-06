#!/usr/bin/env bash
#===============================================================================
# start_prosper_dev.sh — One-shot launcher for the full Prosper stack (dev mode)
#===============================================================================
# This script starts all 5 services + UI for local development:
#   1. PostgreSQL (via docker run) - optional, uses SQLite by default
#   2. Redis (via docker run) - optional, uses memory queue by default
#   3. Puter.js Sidecar (Node.js) - port 3099
#   4. Browser Agent (Node.js/Puppeteer) - port 3001
#   5. Prosper Backend API (FastAPI) - port 8000 (foreground)
#   6. Prosper UI (React/Vite) - served by FastAPI from ui/dist
#
# Prerequisites:
#   - Python 3.11+
#   - Node.js 18+ and pnpm
#   - Chromium at /usr/bin/chromium-browser (or /usr/bin/chromium)
#   - Docker (optional, for Postgres/Redis)
#===============================================================================

set -euo pipefail

# -------- Configuration -------------------------------------------------------
PROSPER_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="${PROSPER_ROOT}/artifacts/prosper-backend"
UI_DIR="${BACKEND_DIR}/prosper-ui-src/artifacts/prosper-ui"
VENV_DIR="${BACKEND_DIR}/venv"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() { echo -e "${GREEN}[+]${NC} $*"; }
warn() { echo -e "${YELLOW}[!]${NC} $*"; }
error() { echo -e "${RED}[✗]${NC} $*" >&2; exit 1; }
info() { echo -e "${BLUE}[i]${NC} $*"; }

# -------- Cleanup: Stop conflicting Docker containers and services ---------
cleanup_conflicts() {
    log "Cleaning up conflicting Docker containers and ports..."

    # Stop and remove any existing prosper-postgres and prosper-redis containers
    docker stop prosper-postgres 2>/dev/null || true
    docker rm -f prosper-postgres 2>/dev/null || true

    docker stop prosper-redis 2>/dev/null || true
    docker rm -f prosper-redis 2>/dev/null || true

    # Try to stop native PostgreSQL if it's using port 5432
    if command -v pg_isready >/dev/null 2>&1; then
        if pg_isready -h localhost -p 5432 >/dev/null 2>&1; then
            log "Native PostgreSQL is running on port 5432 - attempting to stop..."
            # Try different methods to stop PostgreSQL
            if command -v sudo >/dev/null 2>&1; then
                sudo service postgresql stop 2>/dev/null || true
                sudo pg_ctlcluster 16 main stop 2>/dev/null || true
            fi
            # Also try without sudo
            service postgresql stop 2>/dev/null || true
            pg_ctlcluster 16 main stop 2>/dev/null || true
            sleep 2
        fi
    fi

    # Stop any process using port 5432
    if command -v fuser >/dev/null 2>&1; then
        fuser -k 5432/tcp 2>/dev/null || true
    fi

    # Stop any process using port 6379 (Redis)
    if command -v fuser >/dev/null 2>&1; then
        fuser -k 6379/tcp 2>/dev/null || true
    fi

    log "Cleanup complete."
}

# Run cleanup before starting
cleanup_conflicts

# -------- Load nvm if available (for pnpm/node) ------------------------------
if [[ -s "$HOME/.nvm/nvm.sh" ]]; then
    # shellcheck disable=SC1091
    source "$HOME/.nvm/nvm.sh"
    nvm use default 2>/dev/null || nvm use v24.11.1 2>/dev/null || true
fi

# Ensure pnpm is in PATH (explicit nvm path + npm global prefix fallback)
export PATH="$HOME/.nvm/versions/node/v24.11.1/bin:$(npm config get prefix 2>/dev/null || echo "$HOME/.npm-global")/bin:$PATH"

# -------- Helper: Check command exists ---------------------------------------
check_cmd() {
    command -v "$1" >/dev/null 2>&1 || error "$1 not found. Please install it first."
}

# -------- 1. Verify Prerequisites --------------------------------------------
log "Checking prerequisites..."
check_cmd python3
check_cmd node
check_cmd pnpm

# Check Python version
PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
log "Python version: $PYTHON_VERSION"

# Check Node version
NODE_VERSION=$(node -v)
log "Node version: $NODE_VERSION"

# Ensure Chromium is available for Puppeteer
if [[ -x "/usr/bin/chromium-browser" ]]; then
    export PUPPETEER_EXECUTABLE_PATH="/usr/bin/chromium-browser"
elif [[ -x "/usr/bin/chromium" ]]; then
    export PUPPETEER_EXECUTABLE_PATH="/usr/bin/chromium"
else
    warn "Chromium not found at /usr/bin/chromium-browser or /usr/bin/chromium"
    warn "Install chromium-browser or set PUPPETEER_EXECUTABLE_PATH manually"
fi

CHROMIUM_PATH="${PUPPETEER_EXECUTABLE_PATH:-/usr/bin/chromium}"
if [[ ! -x "$CHROMIUM_PATH" ]]; then
    warn "Chromium not found at $CHROMIUM_PATH"
    warn "Install chromium-browser or set PUPPETEER_EXECUTABLE_PATH"
fi

# -------- 2. Load Environment ------------------------------------------------
if [[ -f "${BACKEND_DIR}/.env" ]]; then
    log "Loading environment from ${BACKEND_DIR}/.env"
    # shellcheck disable=SC1090
    set -a
    # shellcheck disable=SC1091
    source "${BACKEND_DIR}/.env"
    set +a
fi

# Defaults for Docker services
export POSTGRES_HOST=${POSTGRES_HOST:-localhost}
export POSTGRES_PORT=${POSTGRES_PORT:-5432}
export POSTGRES_DB=${POSTGRES_DB:-prosper}
export POSTGRES_USER=${POSTGRES_USER:-prosper}
export POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-prosper_dev_password}
export REDIS_HOST=${REDIS_HOST:-localhost}
export REDIS_PORT=${REDIS_PORT:-6379}
export REDIS_PASSWORD=${REDIS_PASSWORD:-}

# Build DATABASE_URL and REDIS_URL if not already set
if [[ -z "${DATABASE_URL:-}" ]]; then
    export DATABASE_URL="postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}:${POSTGRES_PORT}/${POSTGRES_DB}"
fi
if [[ -z "${REDIS_URL:-}" ]]; then
    if [[ -n "${REDIS_PASSWORD}" ]]; then
        export REDIS_URL="redis://:${REDIS_PASSWORD}@${REDIS_HOST}:${REDIS_PORT}"
    else
        export REDIS_URL="redis://${REDIS_HOST}:${REDIS_PORT}"
    fi
fi

# Ensure required directories exist
mkdir -p data data/uploads data/conductor data/shared_contracts data/memory \
    data/staging data/rollback_snapshots data/llm_cache data/game_assets \
    agent/sessions agent/downloads

# -------- 3. Start PostgreSQL & Redis via Docker (if Docker available) -------
if command -v docker >/dev/null 2>&1; then
    log "Starting PostgreSQL and Redis via docker run..."
    # Start PostgreSQL if not already running
    if ! docker ps --format '{{.Names}}' | grep -q "^prosper-postgres$"; then
        log "Starting PostgreSQL container..."
        docker run -d --name prosper-postgres \
            -e POSTGRES_DB="${POSTGRES_DB}" \
            -e POSTGRES_USER="${POSTGRES_USER}" \
            -e POSTGRES_PASSWORD="${POSTGRES_PASSWORD}" \
            -p "${POSTGRES_PORT}:5432" \
            postgres:15-alpine || warn "docker run postgres failed (daemon unavailable?) - continuing, DATABASE_URL from .env will be used instead"
    else
        log "PostgreSQL container already running."
    fi

    # Start Redis if not already running
    if ! docker ps --format '{{.Names}}' | grep -q "^prosper-redis$"; then
        log "Starting Redis container..."
        docker run -d --name prosper-redis \
            -p "${REDIS_PORT}:6379" \
            redis:7-alpine redis-server --appendonly yes || warn "docker run redis failed (daemon unavailable?) - continuing, REDIS_URL from .env will be used instead"
    else
        log "Redis container already running."
    fi

    # Wait for them to be healthy
    log "Waiting for PostgreSQL and Redis to become healthy..."
    for i in {1..30}; do
        if docker exec prosper-postgres pg_isready -U "${POSTGRES_USER}" >/dev/null 2>&1 && \
           docker exec prosper-redis redis-cli ping | grep -q PONG; then
            log "PostgreSQL and Redis are healthy."
            break
        fi
        sleep 2
    done
    if [[ $i -eq 30 ]]; then
        warn "Timed out waiting for PostgreSQL/Redis health checks."
    fi
else
    warn "docker not found; skipping Docker startup. Ensure PostgreSQL and Redis are running manually."
fi

# -------- 4. Verify Service Availability -------------------------------------
log "Verifying service connectivity..."
# PostgreSQL
if pg_isready -h "${POSTGRES_HOST}" -p "${POSTGRES_PORT}" -U "${POSTGRES_USER}" >/dev/null 2>&1; then
    log "PostgreSQL is reachable at ${POSTGRES_HOST}:${POSTGRES_PORT}"
else
    warn "PostgreSQL not reachable at ${POSTGRES_HOST}:${POSTGRES_PORT}"
fi

# Redis - try redis-cli if available, else use docker exec
if command -v redis-cli >/dev/null 2>&1; then
    if redis-cli -h "${REDIS_HOST}" -p "${REDIS_PORT}" ${REDIS_PASSWORD:+-a "$REDIS_PASSWORD"} ping | grep -q PONG; then
        log "Redis is reachable at ${REDIS_HOST}:${REDIS_PORT}"
    else
        warn "Redis not reachable at ${REDIS_HOST}:${REDIS_PORT}"
    fi
else
    # fallback to docker exec
    if docker exec prosper-redis redis-cli ping | grep -q PONG; then
        log "Redis is reachable via docker exec at ${REDIS_HOST}:${REDIS_PORT}"
    else
        warn "Redis not reachable via docker exec at ${REDIS_HOST}:${REDIS_PORT}"
    fi
fi

# -------- 5. Create Virtual Environment & Install Python Deps ---------------
log "Setting up Python virtual environment..."
if [[ ! -d "${VENV_DIR}" ]]; then
    python3 -m venv "${VENV_DIR}"
    log "Virtual environment created at ${VENV_DIR}"
else
    log "Virtual environment already exists at ${VENV_DIR}"
fi

# Activate venv and install dependencies
# shellcheck disable=SC1091
source "${VENV_DIR}/bin/activate"
log "Installing Python dependencies..."
pip install --upgrade pip
pip install -r "${BACKEND_DIR}/requirements.txt" --break-system-packages
log "Python dependencies installed."

# -------- 6. Install UI Dependencies & Build ----------------------------------
log "Installing UI dependencies..."
cd "${BACKEND_DIR}/prosper-ui-src"

export PATH="$HOME/.nvm/versions/node/v24.11.1/bin:$(npm config get prefix 2>/dev/null || echo "$HOME/.npm-global")/bin:$PATH"

if [[ ! -d "node_modules" ]]; then
    pnpm install --frozen-lockfile
fi

log "Building UI for production (served by FastAPI)..."
PORT=8000 BASE_PATH=/ pnpm run build

log "UI built successfully (symlinked to ${BACKEND_DIR}/ui/dist)"
# -------- 7. Start Background Services ---------------------------------------
cd "${BACKEND_DIR}"

# Track PIDs for cleanup
PIDS=()

cleanup() {
    log "Shutting down background services..."
    for pid in "${PIDS[@]}"; do
        if kill -0 "$pid" 2>/dev/null; then
            kill "$pid" 2>/dev/null || true
        fi
    done
    wait "${PIDS[@]}" 2>/dev/null || true
    log "All services stopped."
}
trap cleanup EXIT INT TERM

# 7.1 Puter.js Sidecar
log "Starting Fireworks.js sidecar on port ${FIREWORKS_SIDECAR_PORT:-3099}..."
node "${BACKEND_DIR}/agent/fireworks-sidecar.js" >> "${PROSPER_ROOT}/data/sidecar.log" 2>&1 &
FIREWORKS_PID=$!
PIDS+=($FIREWORKS_PID)
log "  Fireworks.js PID: ${FIREWORKS_PID}"

# 7.2 Browser Agent
log "Starting Browser Agent on port 3001..."
PORT=3001 \
AGENT_SESSIONS_DIR="${BACKEND_DIR}/agent/sessions" \
AGENT_DOWNLOADS_DIR="${BACKEND_DIR}/agent/downloads" \
node "${BACKEND_DIR}/agent/index.js" >> "${PROSPER_ROOT}/data/agent.log" 2>&1 &
AGENT_PID=$!
PIDS+=($AGENT_PID)
log "  Browser Agent PID: ${AGENT_PID}"

# 7.3 Optional: Celery Worker (if Redis available and celery installed)
if [[ -n "${REDIS_URL:-}" ]] && command -v celery >/dev/null 2>&1; then
    log "Starting Celery worker..."
    celery -A core.celery_app worker --loglevel=info --concurrency=2 >> "${PROSPER_ROOT}/data/celery.log" 2>&1 &
    CELERY_PID=$!
    PIDS+=($CELERY_PID)
    log "  Celery Worker PID: ${CELERY_PID}"
else
    warn "Redis not configured or celery not installed - skipping Celery worker"
    warn "Background jobs will run synchronously"
fi

# Give background services time to start
log "Waiting for background services to bind ports..."
sleep 3

# Verify Puter sidecar
if curl -sf "http://localhost:${PUTER_SIDECAR_PORT:-3099}/health" >/dev/null 2>&1; then
    log "Puter.js sidecar is healthy"
else
    warn "Puter.js sidecar health check failed (check ${PROSPER_ROOT}/data/sidecar.log)"
fi

# Verify Browser Agent
if curl -sf "http://localhost:3001/health" >/dev/null 2>&1; then
    log "Browser Agent is healthy"
else
    warn "Browser Agent health check failed (check ${PROSPER_ROOT}/data/agent.log)"

# H7: Prosper v5.51 - Check new GDD endpoints
if curl -sf "http://localhost:8000/upload-gdd" >/dev/null 2>&1; then
 log "/upload-gdd endpoint is available"
else
 warn "/upload-gdd endpoint not responding"
fi

if curl -sf "http://localhost:8000/memory/gdds" >/dev/null 2>&1; then
 log "/memory/gdds endpoint is available"
else
 warn "/memory/gdds endpoint not responding"
fi
fi

# -------- 8. Start FastAPI Backend (Foreground) ------------------------------
log "Starting Prosper FastAPI backend on http://0.0.0.0:${PORT:-8000}"
log "  UI available at: http://localhost:${PORT:-8000}/"
log "  API docs at: http://localhost:${PORT:-8000}/docs"
log "  Builder UI at: http://localhost:${PORT:-8000}/builder"
log "  Health check: http://localhost:${PORT:-8000}/health"
log ""
log "Press Ctrl+C to stop all services"

cd "${BACKEND_DIR}"

# Force polling to avoid inotify limit
export WATCHFILES_FORCE_POLLING=1

exec python -m uvicorn main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}" \
    --log-level "${LOG_LEVEL:-info}"
