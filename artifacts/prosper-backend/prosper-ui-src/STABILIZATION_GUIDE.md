# Prosper Stabilization Features Integration Guide

## Overview
This document describes the new stabilization features added to Prosper for production readiness.

---

## **1. Error Tracking (Sentry)**

### Installation
```bash
pip install sentry-sdk[fastapi]
```

### Configuration
Add to `.env.production`:
```env
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id
ENVIRONMENT=production
```

### Usage in FastAPI
```python
from core.error_tracking import init_sentry
from fastapi import FastAPI

app = FastAPI()
init_sentry()  # Initialize before creating routes
```

### Track Errors
```python
from core.error_tracking import track_error, monitored

# Manual tracking
try:
    something()
except Exception as e:
    track_error(e, context={"user_id": user_id})

# Decorator
@monitored
async def my_function():
    pass
```

---

## **2. Database Connection Pooling**

### Configuration
Add to `.env`:
```env
DATABASE_URL=postgresql://user:password@localhost/prosper
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=3600
DB_POOL_PRE_PING=true
```

### Usage
```python
from core.db_pool import get_db, SessionLocal

# In FastAPI routes
@app.get("/api/games")
async def get_games(db: Session = Depends(get_db)):
    games = db.query(Game).all()
    return games

# Or synchronous
from core.db_pool import get_db_sync

db = get_db_sync()
games = db.query(Game).all()
db.close()
```

### Cleanup
```python
from core.db_pool import close_db

# On application shutdown
@app.on_event("shutdown")
def shutdown():
    close_db()
```

---

## **3. Graceful Degradation**

### Configuration
```env
FALLBACK_ENABLED=true
FALLBACK_CACHE_TTL=3600
```

### Using Model Fallback Chain
```python
from core.graceful_degradation import ModelFallbackChain

chain = ModelFallbackChain([
    {"name": "claude-3-5-sonnet", "provider": "anthropic"},
    {"name": "gpt-4-turbo", "provider": "openai"},
    {"name": "local-7b", "provider": "local"},
])

result = await chain.call(
    prompt="Generate a game",
    provider_keys={"anthropic": api_key}
)

if result["fallback"]:
    print("Service degraded, showing cached result")
else:
    print(f"Generated with {result['model']}")
```

### Using Fallback Decorator
```python
from core.graceful_degradation import with_fallback

@with_fallback(
    cache_key_fn=lambda req: f"game:{req.prompt[:20]}",
    ttl=3600
)
async def generate_game(request):
    return await llm.generate(request.prompt)
```

### Health Check
```python
from core.graceful_degradation import health_check

health = await health_check(["database", "vector_store", "graph_store"])
print(health)  # {"database": True, "vector_store": True, ...}
```

---

## **4. Async Task Queue (Celery)**

### Installation
```bash
pip install celery[redis] redis
```

### Configuration
```env
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1
CELERY_TASK_TIMEOUT=3600
CELERY_SOFT_TIMEOUT=3300
```

### Start Worker
```bash
celery -A core.task_queue worker --loglevel=info
```

### Queue Tasks
```python
from core.task_queue import queue_task, get_task_status

# Queue a background task
task_id = queue_task(
    "prosper.generate_game",
    user_id="user_123",
    prompt="Make a platformer",
    game_id="game_456"
)

# Check status
status = get_task_status(task_id)
print(status)  # {"id": ..., "status": "pending", "result": None}
```

### In FastAPI
```python
@app.post("/api/games/generate")
async def generate_game(request: GameRequest):
    # Queue task instead of blocking
    task_id = queue_task(
        "prosper.generate_game",
        user_id=request.user_id,
        prompt=request.prompt,
        game_id=str(uuid4())
    )

    return {"task_id": task_id, "status": "processing"}

@app.get("/api/tasks/{task_id}")
async def get_task(task_id: str):
    status = get_task_status(task_id)
    return status
```

---

## **5. Onboarding Flow**

### Usage
```python
from core.onboarding import OnboardingManager, OnboardingStep

# Get user's onboarding manager
om = OnboardingManager(user_id="user_123")

# Get current step
current = om.get_current_step()
# {
#   "step": "welcome",
#   "progress": 0.0,
#   "title": "Welcome to Prosper",
#   ...
# }

# Complete a step
await om.complete_step(
    OnboardingStep.API_KEY,
    data={"api_provider": "Anthropic", "api_key": "sk-..."}
)

# Check if onboarded
if om.is_onboarded():
    print("User has completed onboarding")
```

### In FastAPI
```python
@app.get("/api/onboarding/status")
async def get_onboarding_status(user_id: str):
    om = OnboardingManager(user_id)
    return om.get_current_step()

@app.post("/api/onboarding/step")
async def complete_onboarding_step(user_id: str, step: OnboardingStep, data: dict):
    om = OnboardingManager(user_id)
    success = await om.complete_step(step, data)
    return {"success": success, "next_step": om.get_current_step()}
```

---

## **6. API Key Security**

### Configuration
```python
from core.api_security import configure_logging_security

# Call on app startup
configure_logging_security()
```

### Usage
```python
from core.api_security import secure_log, redact_dict, redact_string

# Secure logging decorator
@secure_log(level="info")
async def process_user_data(user_id: str, api_key: str):
    # api_key will be redacted in logs
    pass

# Redact dictionaries
data = {"api_key": "sk-123", "username": "alice"}
safe_data = redact_dict(data)
# {"api_key": "[REDACTED]", "username": "alice"}

# Redact strings
error_msg = "Failed with API key sk-123"
safe_msg = redact_string(error_msg)
# "Failed with API key [REDACTED]"
```

### Error Responses
```python
from core.api_security import sanitize_error_response

try:
    process()
except Exception as e:
    safe_error = sanitize_error_response(e)
    return {"error": safe_error["error"]}
```

---

## **Integration Checklist**

- [ ] Install requirements: `pip install -r requirements-stabilization.txt`
- [ ] Add Sentry DSN to `.env.production`
- [ ] Configure database connection pooling
- [ ] Set up Redis for caching and Celery
- [ ] Start Celery worker: `celery -A core.task_queue worker`
- [ ] Initialize error tracking in FastAPI `main.py`
- [ ] Configure logging security on startup
- [ ] Add health check endpoint
- [ ] Test graceful degradation with simulated LLM failures
- [ ] Test onboarding flow with new users
- [ ] Load test with 100+ concurrent users
- [ ] Monitor Sentry dashboard for errors

---

## **Environment Variables Summary**

```env
# Error Tracking
SENTRY_DSN=https://key@sentry.io/id

# Database
DATABASE_URL=postgresql://user:pass@localhost/prosper
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=3600

# Task Queue
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1
CELERY_TASK_TIMEOUT=3600

# Graceful Degradation
FALLBACK_ENABLED=true
FALLBACK_CACHE_TTL=3600

# Environment
ENVIRONMENT=production
```

---

## **Monitoring**

### Sentry Dashboard
- Monitor error rates and trends
- Set up alerts for critical errors
- Review performance profiles

### Celery Flower
```bash
pip install flower
celery -A core.task_queue flower
# Visit http://localhost:5555
```

### Database Health
Monitor connection pool usage and query latency

### API Latency
Track request/response times for performance

---

## **Troubleshooting**

### "Sentry DSN not configured"
Add `SENTRY_DSN` to `.env.production`

### "Connection pool exhausted"
Increase `DB_POOL_SIZE` or reduce concurrent requests

### "Celery tasks not processing"
Check Redis connection and worker is running: `celery -A core.task_queue worker`

### "Logs show API keys"
Ensure `configure_logging_security()` is called on startup

---

## **Next Steps**

1. ✅ Deploy to production
2. ✅ Monitor Sentry for errors
3. ✅ Load test with real traffic
4. ✅ Adjust pool sizes based on metrics
5. ✅ Set up alerting thresholds
