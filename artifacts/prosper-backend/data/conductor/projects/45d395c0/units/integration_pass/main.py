"""
Entry point for the Coop Arena Shooter game server.
Initializes FastAPI, includes routers, applies middleware.
"""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.middleware.rate_limit import RateLimitMiddleware
from app.routers import auth, inventory, match, economy
from app.database import Base, engine

logging.basicConfig(level=settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

# Create tables (in production use Alembic migrations)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Coop Arena Shooter API",
    version="1.0.0",
    description="Backend for cooperative online arena shooter.",
)

# CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware (in-memory; replace with Redis in production)
app.add_middleware(RateLimitMiddleware, rate_limit=settings.RATE_LIMIT_PER_MINUTE, window_seconds=60)

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(inventory.router, prefix="/inventory", tags=["inventory"])
app.include_router(match.router, prefix="/match", tags=["match"])
app.include_router(economy.router, prefix="/economy", tags=["economy"])

@app.get("/health", tags=["health"])
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)