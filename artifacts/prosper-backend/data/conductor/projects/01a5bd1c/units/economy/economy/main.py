import os
import time
from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from .models import Base
from .api import router as economy_router

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./economy.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Create tables
Base.metadata.create_all(bind=engine)

# API key auth
API_KEY = os.getenv("ECONOMY_API_KEY", "dev-secret-key")  # Will be overridden in production

# Simple rate limiter (in-memory)
RATE_LIMIT = 100  # requests per minute
rate_store = {}

def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host
    now = time.time()
    window_start = now - 60
    # Clean old entries
    rate_store[client_ip] = [t for t in rate_store.get(client_ip, []) if t > window_start]
    if len(rate_store[client_ip]) >= RATE_LIMIT:
        return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
    rate_store[client_ip].append(now)
    return call_next(request)

app = FastAPI(title="Economy Service", version="1.0.0")

# Middleware: rate limiting
@app.middleware("http")
async def rate_limit(request: Request, call_next):
    return rate_limit_middleware(request, call_next)

# Middleware: API key auth
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    # Allow health check without auth
    if request.url.path == "/health":
        return call_next(request)
    api_key = request.headers.get("X-API-Key")
    if api_key != API_KEY:
        return JSONResponse(status_code=401, content={"detail": "Invalid API key"})
    return call_next(request)

# Include router
app.include_router(economy_router)

@app.get("/health")
def health():
    return {"status": "ok"}