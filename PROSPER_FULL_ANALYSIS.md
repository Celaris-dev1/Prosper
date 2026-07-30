# Prosper Full System Analysis

## Overview
Prosper is a self-hosted AI orchestration studio for autonomous game development, debugging, and continuous improvement. It consists of **5 main services** plus a **React/Vite UI**:

1. **Prosper Backend API** (FastAPI) - Main orchestration engine
2. **Puter.js Sidecar** (Node.js) - LLM proxy server (port 3099)
3. **Browser Agent** (Node.js/Puppeteer) - Web scraping & automation (port 3001)
4. **PostgreSQL** - Primary database
5. **Redis** - Caching, sessions, job queue
6. **Prosper UI** (React/Vite/TypeScript) - Frontend dashboard

---

## Service Architecture

### 1. Prosper Backend API (FastAPI)
**Location:** `/artifacts/prosper-backend/`
**Port:** 8000 (configurable via `PORT`)
**Main entry:** `main.py` → creates `_fastapi_app` (wrapped for `/prosper-api` prefix)

**Key Capabilities (50+ route modules):**
- **Core Orchestration:** `/think`, `/act`, `/analyze`, `/run` (Natural Language Goal Runner)
- **Game Development:** `/game`, `/roblox`, `/godot`, `/game/assets`, `/gdd_ingestor`, `/game_conductor*`
- **AI/ML:** `/llm`, `/search`, `/search/mechanic`, `/memory`, `/inspect`
- **Builder/UI:** `/builder`, `/dashboard`, `/scaffold`, `/projects`
- **Content:** `/youtube`, `/viral`, `/broll`, `/remotion`, `/capcut`, `/narrative`
- **Infrastructure:** `/foreman`, `/master`, `/team`, `/database`, `/qa`, `/telemetry`
- **MCP:** `/mcp` (Model Context Protocol client/server)
- **Payments:** `/payments`, `/payments_admin`
- **Production APIs:** `/api/conductor`, `/api/metrics`, `/api/validation`, `/api/webhooks`

### 2. Puter.js Sidecar
**Location:** `/artifacts/prosper-backend/agent/puter-sidecar.js`
**Port:** 3099 (configurable via `PUTER_SIDECAR_PORT`)
**Purpose:** Zero-API-key LLM tier using Puter.com as backend. First in fallback chain.

### 3. Browser Agent (Puppeteer)
**Location:** `/artifacts/prosper-backend/agent/index.js`
**Port:** 3001
**Purpose:** Web scraping, automation, WhatsApp integration, game testing

### 4. PostgreSQL
**Port:** 5432
**Database:** `prosper`
**User:** `prosper`

### 5. Redis
**Port:** 6379
**Purpose:** Celery broker, result backend, caching, sessions

### 6. Prosper UI (React/Vite)
**Location:** `/artifacts/prosper-backend/prosper-ui-src/artifacts/prosper-ui/`
**Build output:** `/artifacts/prosper-backend/ui/dist` (served by FastAPI)
**Dev server:** Port 5173 (proxies `/prosper-api` to backend)

---

## All Environment Variables Required

### Core Settings
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ENVIRONMENT` | Yes | `development` | `development` or `production` |
| `HOST` | No | `0.0.0.0` | Server bind address |
| `PORT` | No | `8000` | API port |
| `DEBUG` | No | `false` | Debug mode |
| `LOG_LEVEL` | No | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |

### Database
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes* | `sqlite+aiosqlite:///./prosper.db` | PostgreSQL for production, SQLite for dev |
| `DB_POOL_SIZE` | No | `20` | Connection pool size |
| `DB_MAX_OVERFLOW` | No | `10` | Max overflow connections |
| `DB_POOL_TIMEOUT` | No | `30` | Connection timeout |
| `DB_POOL_RECYCLE` | No | `3600` | Connection recycle time |

*Required in production (PostgreSQL). SQLite default works for development only.

### LLM Providers (Fallback Chain Order - cost_router.py)
| Variable | Required | Description |
|----------|----------|-------------|
| `PUTER_BASE` | No | Puter.js sidecar endpoint (Step 1) - default: `http://localhost:3099/v1` |
| `GOOGLE_API_KEY` | No | Google Gemini API key (Step 2) - free tier available |
| `GROQ_API_KEY` | No | Groq fast inference (Step 3) - free tier available |
| `OPENROUTER_API_KEY` | No | OpenRouter aggregator (Step 4) - pay-as-you-go |
| `OPENAI_API_KEY` | No | OpenAI API (Step 5) - pay-as-you-go |
| `TOKENMIX_API_KEY` | No | TokenMix last resort (Step 6) |
| `ANTHROPIC_API_KEY` | No | Direct Anthropic calls (NOT in fallback chain) |
| `ANTHROPIC_MODEL` | No | Default: `claude-opus-4-6` |

### Task Queue & Background Jobs
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `CELERY_BROKER_URL` | No | `redis://localhost:6379/0` | Redis for task queue |
| `CELERY_RESULT_BACKEND` | No | `redis://localhost:6379/1` | Redis for results |
| `REDIS_URL` | No | - | Alternative Redis URL |
| `CELERY_TASK_TIMEOUT` | No | `3600` | Max task duration (seconds) |

### Security & Authentication
| Variable | Required | Description |
|----------|----------|-------------|
| `PROSPER_SECRET_KEY` | Yes (prod) | **CRITICAL** - Signing key. Generate: `openssl rand -hex 32`. In production, missing = startup failure. In dev, auto-generated per-process. |
| `CORS_ORIGINS` | No | `http://localhost:3000` | Comma-separated allowed origins |
| `SENTRY_DSN` | No | Sentry error tracking |

### Storage & Memory
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `PROSPER_WORKSPACE_DIR` | No | `/workspace` | Projects, memory, assets |
| `PROSPER_MEMORY_DIR` | No | `/data/memory` | Vector/graph stores |
| `UPSTASH_REDIS_REST_URL` | No | - | Cloud Redis for Layer 2 memory |
| `UPSTASH_REDIS_REST_TOKEN` | No | - | Upstash API token |
| `PROSPER_PROXY_URL` | No | - | Outbound proxy for crawling (HF Spaces etc.) |

### Integrations
| Variable | Required | Description |
|----------|----------|-------------|
| `STRIPE_SECRET_KEY` | No | Stripe payments |
| `STRIPE_WEBHOOK_SECRET` | No | Stripe webhook signing |
| `PAYSTACK_SECRET_KEY` | No | Nigerian payments |
| `GITHUB_TOKEN` | No | GitHub API access |
| `GITHUB_USER` | No | GitHub username |
| `SENDGRID_API_KEY` | No | Email via SendGrid |
| `TELEGRAM_BOT_TOKEN` | No | Telegram notifications |
| `TELEGRAM_CHANNEL_ID` | No | Telegram channel |
| `ROBLOX_API_KEY` | No | Roblox Open Cloud API |
| `ROBLOX_UNIVERSE_ID` | No | Default Roblox universe |
| `ROBLOX_CREATOR_ID` | No | Creator ID (user/group) |
| `LUMA_API_KEY` | No | Luma AI 3D/video |
| `ELEVENLABS_API_KEY` | No | ElevenLabs TTS |

### Monitoring
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `ENABLE_METRICS` | No | `true` | Prometheus metrics |
| `ENABLE_HEALTH_CHECKS` | No | `true` | Health endpoints |
| `HEALTH_CHECK_INTERVAL` | No | `300` | Check interval (seconds) |

### AI Media Generation (v5.3+)
| Variable | Required | Description |
|----------|----------|-------------|
| `STABLE_AUDIO_API_KEY` | No | Stability AI music/SFX |
| `MESHY_API_KEY` | No | Meshy AI 3D models |
| `SLOYD_API_KEY` | No | Sloyd.ai 3D models (primary) |

### MCP (v5.5+)
| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `PROSPER_MCP_CONFIG` | No | `/data/prosper_mcp_servers.json` | MCP server config path |
| `PROSPER_MCP_MAX_ROUNDS` | No | `8` | Max tool-calling rounds |
| `PROSPER_MCP_SERVER_TIMEOUT` | No | `300` | MCP tool call timeout |
| `PROSPER_BASE_URL` | No | `http://localhost:8000` | Base URL for MCP server |

---

## Dev Mode Configuration (`.env`)

For local development, create `.env` in `/artifacts/prosper-backend/` with:

```bash
# Core
ENVIRONMENT=development
HOST=0.0.0.0
PORT=8000
DEBUG=true
LOG_LEVEL=DEBUG

# Database (SQLite for dev)
DATABASE_URL=sqlite+aiosqlite:///./prosper.db
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10

# LLM Providers - ADD YOUR KEYS HERE
# At least ONE is required for LLM functionality
PUTER_BASE=http://localhost:3099/v1
GOOGLE_API_KEY=your-gemini-key
GROQ_API_KEY=your-groq-key
OPENROUTER_API_KEY=your-openrouter-key
OPENAI_API_KEY=your-openai-key
TOKENMIX_API_KEY=your-tokenmix-key
ANTHROPIC_API_KEY=your-anthropic-key

# Queue (Redis optional for dev - uses memory queue)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1
REDIS_URL=redis://localhost:6379/0

# Security - GENERATE YOUR OWN IN PRODUCTION!
PROSPER_SECRET_KEY=dev-secret-change-in-production
CORS_ORIGINS=http://localhost:3000,http://localhost:3001,http://localhost:5173

# Storage
PROSPER_WORKSPACE_DIR=/home/prosper/Desktop/Prosper/artifacts/prosper-backend/data
PROSPER_MEMORY_DIR=/home/prosper/Desktop/Prosper/artifacts/prosper-backend/data/memory

# Optional integrations - add as needed
# TELEGRAM_BOT_TOKEN=
# TELEGRAM_CHANNEL_ID=
# ROBLOX_API_KEY=
# ROBLOX_UNIVERSE_ID=
# ROBLOX_CREATOR_ID=
# STABLE_AUDIO_API_KEY=
# MESHY_API_KEY=
# SLOYD_API_KEY=

# MCP
PROSPER_MCP_CONFIG=/home/prosper/Desktop/Prosper/artifacts/prosper-backend/data/prosper_mcp_servers.json
PROSPER_MCP_MAX_ROUNDS=8
PROSPER_MCP_SERVER_TIMEOUT=300
PROSPER_BASE_URL=http://localhost:8000

# Agent
PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium
AGENT_SERVICE_URL=http://localhost:3001
```

---

## Launch Scripts

### Quick Start (Development)
```bash
cd /home/prosper/Desktop/Prosper
./start_prosper_dev.sh
```

### Using Docker Compose (Production-like)
```bash
cd /home/prosper/Desktop/Prosper
docker-compose up -d
```

### Using Docker Compose (Production)
```bash
cd /home/prosper/Desktop/Prosper
docker-compose -f docker-compose.prod.yml up -d
```

---

## Service Dependencies

```
┌─────────────────┐
│   PostgreSQL    │◄───┐
│    (5432)       │    │
└─────────────────┘    │
                       ▼
┌─────────────────┐    ┌─────────────────┐
│     Redis       │◄───┤  Prosper API    │
│    (6379)       │    │    (8000)       │
└─────────────────┘    └────────┬────────┘
                                │
                    ┌───────────┼───────────┐
                    ▼           ▼           ▼
             ┌──────────┐ ┌──────────┐ ┌──────────┐
             │ Puter.js │ │ Browser  │ │  Prosper │
             │ Sidecar  │ │  Agent   │ │    UI    │
             │  (3099)  │ │  (3001)  │ │ (served  │
             └──────────┘ └──────────┘ │  by API) │
                                      └──────────┘
```

---

## Health Checks
- **API:** `GET http://localhost:8000/health`
- **API Status:** `GET http://localhost:8000/status/summary`
- **UI:** `http://localhost:8000/` (serves React app)
- **Builder UI:** `http://localhost:8000/builder`

---

## Key Files
- **Main entry:** `/artifacts/prosper-backend/main.py`
- **Config:** `/artifacts/prosper-backend/config.py`
- **Environment loader:** `/artifacts/prosper-backend/core/env_loader.py`
- **Setup catalog:** `/artifacts/prosper-backend/core/setup_config.py`
- **Secrets handling:** `/artifacts/prosper-backend/core/secrets.py`
- **Docker dev:** `/artifacts/prosper-backend/start-dev.sh`
- **Docker prod:** `/artifacts/prosper-backend/start-prod.sh`
- **Unified:** `/artifacts/prosper-backend/start.sh`