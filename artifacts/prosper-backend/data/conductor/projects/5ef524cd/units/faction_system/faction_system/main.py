from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from .routers import router as faction_router
from .database import init_db
from .config import settings
import time
from collections import defaultdict
import threading

app = FastAPI(title="Faction System", version="0.1.0")

# Rate limiting (simple in-memory per player)
rate_limit_store = defaultdict(list)
rate_limit_lock = threading.Lock()

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    player_id = request.headers.get("X-Player-ID")  # set by auth dependency? We'll use a placeholder
    # Actually we can extract from auth token, but for simplicity we'll use a header set by auth dependency
    # We'll modify get_current_player to set a header? Better to use a custom dependency.
    # For now, we'll skip rate limiting in middleware and implement in dependency.
    # We'll implement a simple rate limiter in the auth dependency.
    response = await call_next(request)
    return response

# We'll implement rate limiting in dependencies.get_current_player using a global store.
# For simplicity, we'll add a decorator or use a dependency that checks.
# We'll create a separate dependency for rate limiting.

from .dependencies import get_current_player
from fastapi import Depends

# Override get_current_player to include rate limiting? We'll create a new dependency.
# Actually we'll modify dependencies.py to include rate limiting.

# For now, we'll just include the router.
app.include_router(faction_router)

@app.on_event("startup")
def on_startup():
    init_db()