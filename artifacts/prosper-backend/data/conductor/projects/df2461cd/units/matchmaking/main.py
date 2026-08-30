"""
Matchmaking Service - Galaxy Frontier MMO v2

Provides skill-based matchmaking with Redis-backed queue, ELO rating,
region-aware matching, and party support. Uses FastAPI, Redis, JWT auth.
"""

import os
import uuid
from datetime import datetime, timezone
from typing import List, Optional

import redis
from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, validator
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from security import verify_jwt, get_current_player_id
from matchmaking import Matchmaker, PlayerInQueue, MatchResult
from redis_client import get_redis_pool

# --- Configuration ---
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
JWT_SECRET = os.getenv("JWT_SECRET")  # Must be set in production
if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET environment variable is required")

# --- Rate limiting ---
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Matchmaking Service", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# --- Security ---
security = HTTPBearer(auto_error=False)

# --- Redis pool ---
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

# --- Matchmaker instance ---
matchmaker = Matchmaker(redis_client)

# --- Request/Response Models ---
class JoinQueueRequest(BaseModel):
    region: str = Field(..., min_length=2, max_length=10)
    party_size: int = Field(1, ge=1, le=4)
    party_members: Optional[List[str]] = Field(None, description="Player IDs of party members")

    @validator("region")
    def validate_region(cls, v):
        allowed = {"na", "eu", "asia", "sa"}
        if v.lower() not in allowed:
            raise ValueError(f"Region must be one of {allowed}")
        return v.lower()

    @validator("party_members")
    def validate_party_members(cls, v, values):
        if v is not None:
            if len(v) != values.get("party_size", 1) - 1:
                raise ValueError("party_members length must be party_size - 1")
            if len(set(v)) != len(v):
                raise ValueError("party_members must be unique")
        return v

class LeaveQueueRequest(BaseModel):
    pass  # Player identified by JWT

class QueueStatusResponse(BaseModel):
    in_queue: bool
    position: Optional[int] = None
    queue_size: int

class MatchFoundResponse(BaseModel):
    match_id: str
    players: List[str]
    region: str
    server_url: str

# --- Dependency for JWT ---
async def get_current_player(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    player_id = verify_jwt(credentials.credentials, JWT_SECRET)
    if not player_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return player_id

# --- Endpoints ---
@app.post("/queue/join", response_model=QueueStatusResponse)
@limiter.limit("10/minute")
async def join_queue(
    request: Request,
    join_data: JoinQueueRequest,
    player_id: str = Depends(get_current_player)
):
    """
    Add player (and optional party) to matchmaking queue.
    Returns current queue status.
    """
    try:
        player = PlayerInQueue(
            player_id=player_id,
            region=join_data.region,
            party_size=join_data.party_size,
            party_members=join_data.party_members or [],
            elo=await get_player_elo(player_id)  # placeholder, real impl would fetch from auth/persistence
        )
        await matchmaker.add_to_queue(player)
        position = await matchmaker.get_position(player_id)
        queue_size = await matchmaker.get_queue_size(join_data.region)
        return QueueStatusResponse(in_queue=True, position=position, queue_size=queue_size)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to join queue: {str(e)}")

@app.post("/queue/leave")
@limiter.limit("10/minute")
async def leave_queue(
    request: Request,
    player_id: str = Depends(get_current_player)
):
    """Remove player from queue."""
    try:
        await matchmaker.remove_from_queue(player_id)
        return {"status": "left"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to leave queue: {str(e)}")

@app.get("/queue/status", response_model=QueueStatusResponse)
@limiter.limit("30/minute")
async def queue_status(
    request: Request,
    player_id: str = Depends(get_current_player)
):
    """Get current queue status for player."""
    in_queue = await matchmaker.is_in_queue(player_id)
    if in_queue:
        position = await matchmaker.get_position(player_id)
        region = await matchmaker.get_player_region(player_id)
        queue_size = await matchmaker.get_queue_size(region)
        return QueueStatusResponse(in_queue=True, position=position, queue_size=queue_size)
    return QueueStatusResponse(in_queue=False, position=None, queue_size=0)

@app.post("/match/trigger")
@limiter.limit("5/minute")
async def trigger_matchmaking(
    request: Request,
    player_id: str = Depends(get_current_player)
):
    """
    Manually trigger matchmaking scan (for testing/admin).
    In production, a background task runs periodically.
    """
    matches = await matchmaker.run_matchmaking()
    return {"matches_found": len(matches), "matches": matches}

# --- Placeholder for ELO fetch ---
async def get_player_elo(player_id: str) -> int:
    """
    Placeholder: In real implementation, fetch from auth/persistence.
    For now, return a random-ish value based on player_id hash.
    """
    import hashlib
    hash_val = int(hashlib.sha256(player_id.encode()).hexdigest(), 16) % 2000
    return hash_val

# --- Background task (optional) ---
@app.on_event("startup")
async def startup_event():
    # Start background matchmaking loop (in production use asyncio.create_task)
    pass

# --- Run with uvicorn if executed directly ---
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)