# Prosper Setup Guide

## Quick Start

### Option 1: Automatic Setup (Recommended)
```bash
cd prosper_v2
python -m pip install -r requirements.txt
python artifacts/prosper-backend/main.py
```

The setup wizard will run automatically on first start if `.env` doesn't exist.

### Option 2: Manual Setup
```bash
cp .env.example .env
# Edit .env with your configuration
python -m uvicorn artifacts.prosper-backend.main:app --reload
```

### Option 3: Reconfigure Anytime
```bash
./prosper-setup
```

## Environment Variables

### Required
- `DATABASE_URL` - Database connection string
- `ANTHROPIC_API_KEY` (or other LLM key) - AI model API key

### Important
- `ENVIRONMENT` - Set to "production" when launching
- `CELERY_BROKER_URL` - Redis for background tasks
- `PROSPER_SECRET_KEY` - Secret for signing tokens

### Optional
- LLM providers (OpenAI, Google, Groq, etc.)
- Integrations (Stripe, GitHub, SendGrid, etc.)
- Monitoring (Sentry)

See `artifacts/prosper-backend/core/setup_config.py` for complete list.

## Setup Wizard Features

### Interactive Prompts
- Clear descriptions for each setting
- Sensible defaults
- Validation before saving

### Configuration Review
- Preview all settings before saving
- Redacts secrets automatically
- Easy to reconfigure if needed

### Smart Defaults
- Development settings for local testing
- SQLite by default (upgrade to PostgreSQL later)
- All optional integrations skipped by default

## Environment Files

- `.env` - Your configuration (created by wizard)
- `.env.example` - Template for manual setup
- `setup_config.py` - Complete variable catalog

## Troubleshooting

### Wizard not running?
Ensure `rich` is installed:
```bash
pip install rich
```

### Missing variables?
Run wizard again:
```bash
./prosper-setup
```

### Can't connect to database?
Check:
- PostgreSQL is running
- Connection string is correct
- User has database creation rights

### Redis not working?
- Install Redis: `brew install redis` (macOS) or `apt-get install redis-server` (Linux)
- Start it: `redis-server`
- Check connection: `redis-cli PING`

## Production Deployment

1. Run setup wizard with production environment
2. Use PostgreSQL instead of SQLite
3. Configure all LLM providers
4. Set up Redis for task queue
5. Enable error tracking (Sentry)
6. Configure integrations (Stripe, etc.)
7. Set proper CORS origins
8. Generate strong SECRET_KEY

## Documentation

- Full variable reference: `artifacts/prosper-backend/core/setup_config.py`
- Wizard code: `artifacts/prosper-backend/core/setup_wizard_interactive.py`
- First run logic: `artifacts/prosper-backend/core/first_run.py`
