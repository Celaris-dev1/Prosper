#!/usr/bin/env bash
#===============================================================================
# start_prosper.sh — Production-ready launcher for Prosper stack
#===============================================================================
# This script can run in two modes:
#   - DEV MODE (default): Uses SQLite, memory queue, --reload
#   - PROD MODE: Uses PostgreSQL/Redis, multiple workers, no reload
#
# Usage:
#   ./start_prosper.sh           # Development mode
#   PROSPER_ENV=production ./start_prosper.sh   # Production mode
#===============================================================================

set -euo pipefail

# -------- Configuration -------------------------------------------------------
PROSPER_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="${PROSPER_ROOT}/artifacts/prosper-backend"
UI_DIR="${BACKEND_DIR}/prosper-ui-src/artifacts/prosper-ui"
VENV_DIR="${BACKEND_DIR}/venv"

# Detect mode
# PROSPER_ENV from environment or default to development
PROSPER_ENV="${PROSPER_ENV:-development}"
IS_PRODUCTION=false
if [[ "${PROSPER_ENV}" == "production" ]]; then
    IS_PRODUCTION=true
fi

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() { echo -e "${GREEN}[+]${NC} $*"; }
warn() { echo -e "${YELLOW}[!]${NC} $*"; }
error() { echo -e "${RED}[✗]${NC} $*" >&2; exit 1; }
info() { echo -e "${BLUE}[i]${NC} $*"; }

# -------- Load Environment ----------------------------------------------------
ENV_FILE="${BACKEND_DIR}/.env"
if [[ -f "${ENV_FILE}" ]]; then
    log "Loading environment from ${ENV_FILE}"
    # shellcheck disable=SC1091
    set -a
    source "${ENV_FILE}"
    set +a
else
    warn "No .env file at ${ENV_FILE}"
    if [[ -f "${PROSPER_ROOT}/.env.example" ]]; then
        log "Copying .env.example to ${ENV_FILE}"
        cp "${PROSPER_ROOT}/.env.example" "${ENV_FILE}"
        # shellcheck disable=SC1091
        set -a
        source "${ENV_FILE}"
        set +a
    else
        error "No .env.example found either!"
    fi
fi

# Override with correct local paths
export PROSPER_DATA_DIR="${BACKEND_DIR}/data"
export PROSPER_UPLOAD_DIR="${BACKEND_DIR}/data/uploads"
export PROSPER_WORKSPACE_DIR="${BACKEND_DIR}/data"
export PROSPER_WORKSPACE="${BACKEND_DIR}/data/conductor"
export PROSPER_SHARED_CONTRACTS_DIR="${BACKEND_DIR}/data/shared_contracts"
export PROSPER_MEMORY_DIR="${BACKEND_DIR}/data/memory"
export PROSPER_SKILLS_DB="${BACKEND_DIR}/data/prosper_skills.jsonl"
export PROSPER_TERMINAL_LOG="${BACKEND_DIR}/data/terminal.log"
export PROSPER_MCP_CONFIG="${BACKEND_DIR}/data/prosper_mcp_servers.json"

export PUPPETEER_EXECUTABLE_PATH="${PUPPETEER_EXECUTABLE_PATH:-/usr/bin/chromium}"
export PUPPETEER_SKIP_CHROMIUM_DOWNLOAD="true"

# Default ports
export PORT="${PORT:-8000}"
export FIREWORKS_SIDECAR_PORT="${FIREWORKS_SIDECAR_PORT:-3099}"

# -------- Create Data Directories --------------------------------------------
mkdir -p \
    "${PROSPER_DATA_DIR}" \
    "${PROSPER_UPLOAD_DIR}" \
    "${PROSPER_WORKSPACE}" \
    "${PROSPER_SHARED_CONTRACTS_DIR}" \
    "${PROSPER_MEMORY_DIR}" \
    "${PROSPER_DATA_DIR}/staging" \
    "${PROSPER_DATA_DIR}/rollback_snapshots" \
    "${PROSPER_DATA_DIR}/llm_cache" \
    "${PROSPER_DATA_DIR}/game_assets" \
    "${BACKEND_DIR}/agent/sessions" \
    "${BACKEND_DIR}/agent/downloads"

# -------- Python Virtual Environment -----------------------------------------
if [[ ! -d "${VENV_DIR}" ]]; then
    log "Creating virtual environment..."
    python3 -m venv "${VENV_DIR}"
fi

# shellcheck disable=SC1091
source "${VENV_DIR}/bin/activate"

pip install --quiet --upgrade pip setuptools wheel

if [[ "${IS_PRODUCTION}" == "true" ]]; then
    log "Installing production dependencies..."
    pip install --quiet -r "${BACKEND_DIR}/requirements-prod.txt"
else
    log "Installing development dependencies..."
    pip install --quiet -r "${BACKEND_DIR}/requirements.txt"
    pip install --quiet -r "${BACKEND_DIR}/requirements-prod.txt" 2>/dev/null || true
fi

# -------- UI Build (Production only - dev uses Vite dev server) --------------
if [[ "${IS_PRODUCTION}" == "true" ]]; then
    log "Building UI for production..."
    cd "${UI_DIR}"
    if [[ ! -d "node_modules" ]]; then
        pnpm install --frozen-lockfile
    fi
    pnpm run build

    UI_DIST="${BACKEND_DIR}/ui/dist"
    if [[ -d "${UI_DIST}" && -f "${UI_DIST}/index.html" ]]; then
        log "UI built successfully"
    else
        ALT_DIST="${UI_DIR}/dist/public"
        if [[ -d "${ALT_DIST}" && -f "${ALT_DIST}/index.html" ]]; then
            mkdir -p "${UI_DIST}"
            cp -r "${ALT_DIST}/." "${UI_DIST}/"
            log "UI copied from alternative location"
        else
            error "UI build not found"
        fi
    fi
fi

# -------- Background Services -------------------------------------------------
cd "${BACKEND_DIR}"

PIDS=()

cleanup() {
    log "Shutting down..."
    for pid in "${PIDS[@]}"; do
        kill -0 "$pid" 2>/dev/null && kill "$pid" 2>/dev/null || true
    done
    wait "${PIDS[@]}" 2>/dev/null || true
    log "Stopped."
}
trap cleanup EXIT INT TERM

# Fireworks.js Sidecar
log "Starting Fireworks.js sidecar on port ${FIREWORKS_SIDECAR_PORT:-3099}..."
node "${BACKEND_DIR}/agent/fireworks-sidecar.js" >> "${PROSPER_DATA_DIR}/sidecar.log" 2>&1 &
PIDS+=($!)

# Browser Agent
log "Starting Browser Agent on port 3001..."
PORT=3001 \
AGENT_SESSIONS_DIR="${BACKEND_DIR}/agent/sessions" \
AGENT_DOWNLOADS_DIR="${BACKEND_DIR}/agent/downloads" \
node "${BACKEND_DIR}/agent/index.js" >> "${PROSPER_DATA_DIR}/agent.log" 2>&1 &
PIDS+=($!)

# Celery (production only, requires Redis)
if [[ "${IS_PRODUCTION}" == "true" ]] && [[ -n "${REDIS_URL:-}" ]] && command -v celery >/dev/null 2>&1; then
    log "Starting Celery worker..."
    celery -A core.celery_app worker --loglevel=info --concurrency="${CELERY_CONCURRENCY:-4}" >> "${PROSPER_DATA_DIR}/celery.log" 2>&1 &
    PIDS+=($!)

    log "Starting Celery beat..."
    celery -A core.celery_app beat --loglevel=info >> "${PROSPER_DATA_DIR}/celery_beat.log" 2>&1 &
    PIDS+=($!)
fi

sleep 2

# -------- Start FastAPI -------------------------------------------------------
log "Starting Prosper API on http://0.0.0.0:${PORT} (${PROSPER_ENV} mode)"
log "  UI: http://localhost:${PORT}/"
log "  API Docs: http://localhost:${PORT}/docs"
log "  Builder: http://localhost:${PORT}/builder"
log "  Health: http://localhost:${PORT}/health"

cd "${BACKEND_DIR}"

# Convert LOG_LEVEL to lowercase for uvicorn
UVICORN_LOG_LEVEL=$(echo "${LOG_LEVEL:-debug}" | tr '[:upper:]' '[:lower:]')

# Force polling to avoid inotify limit
export WATCHFILES_FORCE_POLLING=1

if [[ "${IS_PRODUCTION}" == "true" ]]; then
    exec python -m uvicorn main:app \
        --host 0.0.0.0 \
        --port "${PORT}" \
        --workers "${UVICORN_WORKERS:-4}" \
        --log-level "${UVICORN_LOG_LEVEL}"
else
    exec python -m uvicorn main:app \
        --host 0.0.0.0 \
        --port "${PORT}" \
        --log-level "${UVICORN_LOG_LEVEL}"
fi