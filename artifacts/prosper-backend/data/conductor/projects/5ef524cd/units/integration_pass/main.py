"""
Space MMO Server - Entry point
Integrates all service modules and starts the FastAPI application.
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from config import settings
from middleware import AuthMiddleware, limiter

# Import routers from all dependent modules
from auth_server import router as auth_router
from persistence_layer import router as persistence_router
from world_server import router as world_router
from matchmaking import router as matchmaking_router
from chat_system import router as chat_router
from player_controller import router as player_router
from combat_system import router as combat_router
from economy_engine import router as economy_router
from faction_system import router as faction_router
from economy_simulator import router as economy_sim_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("space_mmo")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown events for the application."""
    logger.info("Starting Space MMO server...")
    # Initialize database connections, caches, etc. here
    yield
    logger.info("Shutting down Space MMO server...")

app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url=None,
)

# CORS (development only; restrict in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Authentication middleware (applied to all routes)
app.add_middleware(AuthMiddleware)

# Include routers with prefixes
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(persistence_router, prefix="/persistence", tags=["persistence"])
app.include_router(world_router, prefix="/world", tags=["world"])
app.include_router(matchmaking_router, prefix="/matchmaking", tags=["matchmaking"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])
app.include_router(player_router, prefix="/player", tags=["player"])
app.include_router(combat_router, prefix="/combat", tags=["combat"])
app.include_router(economy_router, prefix="/economy", tags=["economy"])
app.include_router(faction_router, prefix="/faction", tags=["faction"])
app.include_router(economy_sim_router, prefix="/economy-sim", tags=["economy-sim"])

@app.get("/")
async def root():
    """Root endpoint for basic info."""
    return {"message": "Space MMO Server running", "version": "1.0.0"}

@app.get("/health", include_in_schema=False)
async def health():
    """Health check for load balancers and monitoring."""
    return {"status": "ok", "service": settings.app_name}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )