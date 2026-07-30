# Prosper Quick Start Guide

## 📋 Project Overview

**Prosper** is a self-hosted AI orchestration studio for autonomous game development with 6 services:
1. **Prosper Backend API** (FastAPI) - Port 8000
2. **Puter.js Sidecar** (LLM proxy) - Port 3099
3. **Browser Agent** (Puppeteer) - Port 3001
4. **PostgreSQL** - Port 5432
5. **Redis** - Port 6379
6. **Prosper UI** (React/Vite) - Served by API

---

## 🚀 Quick Start (3 Options)

### Option 1: Native Development (Recommended for Development)
```bash
# 1. Run setup check
./check_setup.sh

# 2. Add at least ONE LLM API key to artifacts/prosper-backend/.env
#    (Google Gemini, Groq, OpenRouter, OpenAI, or TokenMix)

# 3. Install system dependencies
sudo apt-get update && sudo apt-get install -y chromium-browser

# 4. Start everything
./start_prosper.sh
```

### Option 2: Docker Development (All services containerized)
```bash
# 1. Add LLM API keys to artifacts/prosper-backend/.env
# 2. Start with Docker Compose
docker-compose -f docker-compose.yml -f docker-compose.override.yml up -d

# 3. View logs
docker-compose -f docker-compose.yml -f docker-compose.override.yml logs -f prosper-api
```

### Option 3: Production Deployment
```bash
# 1. Configure production .env with real secrets
# 2. Generate PROSPER_SECRET_KEY: openssl rand -hex 32
# 3. Set DATABASE_URL to PostgreSQL
# 4. Deploy
docker-compose -f docker-compose.prod.yml up -d
```

---

## 🔑 Required Configuration

**Minimum `.env` (artifacts/prosper-backend/.env):**
```bash
# At least ONE LLM key required:
GOOGLE_API_KEY=your-gemini-key          # Free: https://makersuite.google.com/app/apikey
GROQ_API_KEY=your-groq-key              # Free: https://console.groq.com/
OPENROUTER_API_KEY=your-openrouter-key  # Pay: https://openrouter.ai/keys

# Auto-configured for dev:
ENVIRONMENT=development
DATABASE_URL=sqlite+aiosqlite:///./prosper.db
PROSPER_SECRET_KEY=dev-secret-key-change-in-production
```

---

## 🌐 Access Points

| Service | URL |
|---------|-----|
| **Prosper UI** | http://localhost:8000/ |
| **API Documentation** | http://localhost:8000/docs |
| **Builder UI** | http://localhost:8000/builder |
| **Health Check** | http://localhost:8000/health |
| **Puter Sidecar** | http://localhost:3099/health |
| **Browser Agent** | http://localhost:3001/health |

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `start_prosper.sh` | Main launcher (dev/prod modes) |
| `start_prosper_dev.sh` | Detailed dev launcher with all services |
| `check_setup.sh` | Verify prerequisites & configuration |
| `artifacts/prosper-backend/.env` | Environment configuration |
| `docker-compose.yml` | Base Docker services |
| `docker-compose.override.yml` | Dev overrides (hot reload, etc.) |
| `docker-compose.prod.yml` | Production deployment |
| `PROSPER_FULL_ANALYSIS.md` | Complete system analysis |

---

## 🛠 Common Commands

```bash
# Check setup
./check_setup.sh

# Start dev mode
./start_prosper.sh

# Start with Docker
docker-compose -f docker-compose.yml -f docker-compose.override.yml up -d

# Stop Docker
docker-compose -f docker-compose.yml -f docker-compose.override.yml down

# View logs
docker-compose logs -f prosper-api

# Rebuild UI
cd artifacts/prosper-backend/prosper-ui-src/artifacts/prosper-ui && pnpm run build

# Run tests
cd artifacts/prosper-backend && python -m pytest
```

---

## 🔧 Troubleshooting

| Issue | Solution |
|-------|----------|
| "No LLM keys configured" | Add at least one API key to `.env` |
| Chromium not found | `sudo apt-get install chromium-browser` |
| pnpm not found | `npm install -g pnpm` |
| Port 8000 in use | Change `PORT` in `.env` or kill process |
| PostgreSQL connection failed | Ensure Docker containers are running |
| UI not loading | Run `pnpm run build` in UI directory |

---

## 📚 Documentation

- **Full Analysis:** `PROSPER_FULL_ANALYSIS.md`
- **Master Reference:** `Prosper.md`
- **Setup Wizard:** Available at `/setup` when first running
- **API Docs:** `/docs` endpoint when running

---

## 🎯 Next Steps

1. **Add LLM API keys** to `.env` (at least one)
2. **Run** `./check_setup.sh` to verify
3. **Start** with `./start_prosper.sh`
4. **Open** http://localhost:8000/ in browser
5. **Explore** the Builder UI at http://localhost:8000/builder

---

*Prosper v5.5 — P.R.O.S.P.E.R: Proactive Recursive Orchestration System for Persistent Execution & Reasoning*