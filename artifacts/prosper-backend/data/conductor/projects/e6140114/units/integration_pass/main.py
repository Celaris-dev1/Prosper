"""
Coop Arena Shooter v5 - Integration Entry Point
Wires all sub-system routers into a single FastAPI application.
"""
import logging
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.config import settings
from app.security import get_current_user, verify_api_key
from auth_server import router as auth_router
from player_controller import router as player_router
from combat_system import router as combat_router
from enemy_ai import router as enemy_router
from inventory_system import router as inventory_router
from economy_simulator import router as economy_router
from balance_validator import router as balance_router
from world_server import router as world_router
from persistence_layer import database, init_db

# Logging setup
logging.basicConfig(level=settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

# Rate limiter
limiter = Limiter(key_func=get_remote_address)

# Create FastAPI app
app = FastAPI(
    title="Coop Arena Shooter v5 API",
    version="5.0.0",
    description="Backend services for a cooperative arena shooter.",
    docs_url="/docs" if settings.ENABLE_DOCS else None,
    redoc_url=None,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limit exception handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Include sub-system routers
app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(player_router, prefix="/api/players", tags=["players"], dependencies=[Depends(get_current_user)])
app.include_router(combat_router, prefix="/api/combat", tags=["combat"], dependencies=[Depends(get_current_user)])
app.include_router(enemy_router, prefix="/api/enemies", tags=["enemies"], dependencies=[Depends(get_current_user)])
app.include_router(inventory_router, prefix="/api/inventory", tags=["inventory"], dependencies=[Depends(get_current_user)])
app.include_router(economy_router, prefix="/api/economy", tags=["economy"], dependencies=[Depends(get_current_user)])
app.include_router(balance_router, prefix="/api/balance", tags=["balance"], dependencies=[Depends(get_current_user)])
app.include_router(world_router, prefix="/api/world", tags=["world"], dependencies=[Depends(get_current_user)])

# Startup event: initialize DB
@app.on_event("startup")
async def on_startup():
    await init_db()
    logger.info("Database initialized.")

# Health check (no auth required, but rate limited)
@app.get("/health", tags=["health"])
@limiter.limit("5/minute")
async def health():
    return {"status": "ok"}

# API key verification for internal services (optional)
@app.get("/internal/verify", tags=["internal"])
async def internal_verify(api_key: str = Depends(verify_api_key)):
    return {"valid": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )