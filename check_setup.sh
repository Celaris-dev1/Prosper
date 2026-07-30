#!/usr/bin/env bash
# Check Prosper Development Setup
# Verifies all prerequisites and configuration

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() { echo -e "${GREEN}[✓]${NC} $*"; }
warn() { echo -e "${YELLOW}[!]${NC} $*"; }
error() { echo -e "${RED}[✗]${NC} $*"; }
info() { echo -e "${BLUE}[i]${NC} $*"; }

PROSPER_ROOT="/home/prosper/Desktop/Prosper"
BACKEND_DIR="${PROSPER_ROOT}/artifacts/prosper-backend"
ENV_FILE="${BACKEND_DIR}/.env"

echo "============================================================"
echo "  Prosper Development Setup Verification"
echo "============================================================"
echo ""

# Check 1: Project structure
info "Checking project structure..."
[[ -d "${BACKEND_DIR}" ]] && log "Backend directory exists" || error "Backend directory not found"
[[ -f "${BACKEND_DIR}/main.py" ]] && log "main.py found" || error "main.py not found"
[[ -f "${BACKEND_DIR}/config.py" ]] && log "config.py found" || error "config.py not found"
[[ -f "${BACKEND_DIR}/requirements.txt" ]] && log "requirements.txt found" || error "requirements.txt not found"
[[ -f "${BACKEND_DIR}/requirements-prod.txt" ]] && log "requirements-prod.txt found" || warn "requirements-prod.txt not found (optional for dev)"

# Check 2: .env file
info "Checking environment configuration..."
if [[ -f "${ENV_FILE}" ]]; then
    log ".env file exists at ${ENV_FILE}"
    # Check for required vars
    source "${ENV_FILE}" 2>/dev/null || true

    # Count total env vars in file
    TOTAL_VARS=$(grep -c '^[A-Z_][A-Z0-9_]*=' "${ENV_FILE}" 2>/dev/null || echo "0")
    log "Total environment variables defined: ${TOTAL_VARS}"

    # Check LLM keys
    LLM_KEYS_SET=0
    for key in GOOGLE_API_KEY GROQ_API_KEY OPENROUTER_API_KEY OPENAI_API_KEY TOKENMIX_API_KEY ANTHROPIC_API_KEY; do
        if [[ -n "${!key:-}" ]]; then
            log "  ${key} is set"
            LLM_KEYS_SET=$((LLM_KEYS_SET + 1))
        fi
    done

    if [[ $LLM_KEYS_SET -eq 0 ]]; then
        warn "No LLM API keys configured! At least one is required for AI features."
        info "  Get free keys from:"
        info "    - Google Gemini: https://makersuite.google.com/app/apikey"
        info "    - Groq: https://console.groq.com/"
        info "    - OpenRouter: https://openrouter.ai/keys"
    else
        log "Found $LLM_KEYS_SET LLM provider(s) configured"
    fi

    # Check PROSPER_SECRET_KEY
    if [[ "${PROSPER_SECRET_KEY:-}" == "dev-secret-key-change-in-production" ]]; then
        warn "PROSPER_SECRET_KEY is using default dev value (OK for development)"
    elif [[ -n "${PROSPER_SECRET_KEY:-}" ]]; then
        log "PROSPER_SECRET_KEY is configured"
    else
        warn "PROSPER_SECRET_KEY not set (will be auto-generated in dev)"
    fi

    # Check Puter sidecar
    if [[ -n "${PUTER_BASE:-}" ]]; then
        log "PUTER_BASE configured: ${PUTER_BASE}"
    else
        warn "PUTER_BASE not set (Puter.js sidecar is first in LLM fallback chain)"
    fi

    # Check database
    if [[ -n "${DATABASE_URL:-}" ]]; then
        log "DATABASE_URL: ${DATABASE_URL}"
    else
        warn "DATABASE_URL not set (will use SQLite default)"
    fi

    # Check Redis
    if [[ -n "${REDIS_URL:-}" ]]; then
        log "REDIS_URL configured"
    else
        warn "REDIS_URL not set (will use memory queue)"
    fi

    # Check workspace paths
    if [[ -n "${PROSPER_WORKSPACE_DIR:-}" ]]; then
        log "PROSPER_WORKSPACE_DIR: ${PROSPER_WORKSPACE_DIR}"
    fi

else
    error ".env file not found! Run setup or copy .env.example"
fi

# Check 3: Python
info "Checking Python..."
if command -v python3 >/dev/null; then
    PY_VER=$(python3 --version | cut -d' ' -f2)
    log "Python ${PY_VER} found"
    if python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"; then
        log "Python >= 3.11 (OK)"
    else
        warn "Python 3.11+ recommended, found ${PY_VER}"
    fi
else
    error "Python 3 not found"
fi

# Check 4: Node.js & pnpm
info "Checking Node.js..."
if command -v node >/dev/null; then
    NODE_VER=$(node --version)
    log "Node.js ${NODE_VER} found"
else
    error "Node.js not found"
fi

if command -v pnpm >/dev/null; then
    PNPM_VER=$(pnpm --version)
    log "pnpm ${PNPM_VER} found"
else
    warn "pnpm not found - install with: npm install -g pnpm"
fi

# Check 5: Chromium
info "Checking Chromium for Puppeteer..."
CHROMIUM_PATH="${PUPPETEER_EXECUTABLE_PATH:-/usr/bin/chromium}"
if [[ -f "${CHROMIUM_PATH}" ]] || command -v chromium >/dev/null || command -v chromium-browser >/dev/null; then
    log "Chromium found"
else
    warn "Chromium not found at ${CHROMIUM_PATH}"
    info "  Install: sudo apt-get install chromium-browser"
fi

# Check 6: Optional services
info "Checking optional services..."
if command -v docker >/dev/null && docker info >/dev/null 2>&1; then
    log "Docker is running"
    if docker ps --format '{{.Names}}' | grep -q "prosper-postgres"; then
        log "  PostgreSQL container running"
    fi
    if docker ps --format '{{.Names}}' | grep -q "prosper-redis"; then
        log "  Redis container running"
    fi
else
    warn "Docker not running (PostgreSQL/Redis will need manual setup)"
fi

# Check 7: UI
info "Checking UI..."
UI_DIR="${BACKEND_DIR}/prosper-ui-src/artifacts/prosper-ui"
[[ -d "${UI_DIR}" ]] && log "UI source found" || error "UI source not found"
[[ -f "${UI_DIR}/package.json" ]] && log "UI package.json found" || error "UI package.json not found"

# Check 8: Agent
info "Checking Browser Agent..."
[[ -f "${BACKEND_DIR}/agent/index.js" ]] && log "Agent index.js found" || error "Agent not found"
[[ -f "${BACKEND_DIR}/agent/package.json" ]] && log "Agent package.json found" || error "Agent package.json not found"
[[ -f "${BACKEND_DIR}/agent/puter-sidecar.js" ]] && log "Puter sidecar found" || warn "Puter sidecar not found"

# Check 9: Data directories
info "Checking data directories..."
for dir in data data/uploads data/conductor data/shared_contracts data/memory; do
    if [[ -d "${BACKEND_DIR}/${dir}" ]]; then
        log "  ${dir} exists"
    else
        warn "  ${dir} missing (will be created on start)"
    fi
done

echo ""
echo "============================================================"
echo "  Setup Summary"
echo "============================================================"
echo ""
info "To start Prosper in development mode:"
echo "  cd ${PROSPER_ROOT}"
echo "  ./start_prosper.sh"
echo ""
info "Or with Docker (includes PostgreSQL + Redis):"
echo "  cd ${PROSPER_ROOT}"
echo "  docker-compose -f docker-compose.yml -f docker-compose.override.yml up -d"
echo ""
info "Access points after startup:"
echo "  - UI:           http://localhost:8000/"
echo "  - API Docs:     http://localhost:8000/docs"
echo "  - Builder:      http://localhost:8000/builder"
echo "  - Health:       http://localhost:8000/health"
echo ""
info "Required before first run:"
echo "  1. Add at least one LLM API key to ${ENV_FILE}"
echo "  2. Install Chromium: sudo apt-get install chromium-browser"
echo "  3. (Optional) Start Docker for PostgreSQL/Redis"
echo ""