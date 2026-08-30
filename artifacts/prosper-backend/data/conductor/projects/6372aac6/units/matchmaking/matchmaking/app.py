from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import Optional

import jwt
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from .matchmaking import MatchmakingService, WorldServerClient
from .models import MatchmakingRequest, MatchmakingResponse, Player
from .redis_client import RedisClient

# Configuration from environment
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
AUTH_PUBLIC_KEY = os.getenv("AUTH_PUBLIC_KEY", "")  # In production, fetch from auth_server JWKS
WORLD_SERVER_URL = os.getenv("WORLD_SERVER_URL", "http://world-server:8000")

# Rate limiting
limiter = Limiter(key_func=get_remote_address)

# Security
security = HTTPBearer(auto_error=False)


def verify_jwt(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    token = credentials.credentials
    try:
        payload = jwt.decode(token, AUTH_PUBLIC_KEY, algorithms=["RS256"])
        return payload
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


# Global service instances
redis_client: RedisClient
matchmaking_service: MatchmakingService


@asynccontextmanager
async def lifespan(app: FastAPI):
    global redis_client, matchmaking_service
    redis_client = RedisClient(REDIS_URL)
    world_server = WorldServerClient(WORLD_SERVER_URL)
    matchmaking_service = MatchmakingService(redis_client, world_server)
    await matchmaking_service.start()
    yield
    await matchmaking_service.stop()
    await redis_client.close()


app = FastAPI(title="Celaris Matchmaking Service", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/matchmaking/queue", response_model=MatchmakingResponse)
@limiter.limit("10/minute")
async def enqueue(
    request: Request,
    match_request: MatchmakingRequest,
    auth_payload: dict = Depends(verify_jwt),
):
    # Ensure the authenticated user matches the player_id
    if auth_payload.get("sub") != match_request.player_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot queue for another player")

    player = Player(
        id=match_request.player_id,
        elo=auth_payload.get("elo", 1000),  # ELO from auth server or profile
        region=match_request.region,
        party_id=match_request.party_id,
    )
    ticket_id = await matchmaking_service.enqueue(player, match_request.mode, match_request.queue_type)
    return MatchmakingResponse(
        ticket_id=ticket_id,
        status="queued",
        estimated_wait_time=30,  # placeholder
    )


@app.delete("/matchmaking/queue")
@limiter.limit("10/minute")
async def cancel(
    request: Request,
    match_request: MatchmakingRequest,
    auth_payload: dict = Depends(verify_jwt),
):
    if auth_payload.get("sub") != match_request.player_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot cancel for another player")
    await matchmaking_service.cancel(
        match_request.player_id,
        match_request.region,
        match_request.mode,
        match_request.queue_type,
    )
    return {"status": "cancelled"}


@app.get("/matchmaking/status/{ticket_id}")
@limiter.limit("30/minute")
async def status(ticket_id: str, auth_payload: dict = Depends(verify_jwt)):
    # In a real implementation, we'd store ticket->player mapping and check queue state.
    # For now, return a generic status.
    return {"ticket_id": ticket_id, "status": "queued"}