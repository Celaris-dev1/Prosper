import os
import time
import uuid
from typing import Optional
from fastapi import FastAPI, HTTPException, Depends, Header, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from matchmaking_models import (
    QueueJoinRequest, QueueJoinResponse, QueueStatusResponse,
    MatchAcceptRequest, MatchResultRequest, MatchResultResponse,
    Region
)
from matchmaking_queue import MatchmakingQueue

app = FastAPI(title="Matchmaking Service", version="1.0.0")

# Rate limiting
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Initialize queue
queue = MatchmakingQueue()

# Placeholder auth dependency
async def verify_token(authorization: str = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    # In production, validate JWT with auth_server.
    # For now, accept any non-empty token.
    return {"user_id": "test_user"}  # placeholder

@app.post("/queue/join", response_model=QueueJoinResponse)
@limiter.limit("10/minute")
async def join_queue(
    request: Request,
    join_req: QueueJoinRequest,
    auth: dict = Depends(verify_token)
):
    try:
        queue_id = queue.join_queue(
            player_id=join_req.player_id,
            region=join_req.region,
            elo=join_req.elo,
            party_id=join_req.party_id
        )
        return QueueJoinResponse(queue_id=queue_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/queue/leave")
@limiter.limit("10/minute")
async def leave_queue(
    request: Request,
    player_id: str,
    auth: dict = Depends(verify_token)
):
    success = queue.leave_queue(player_id)
    if not success:
        raise HTTPException(status_code=404, detail="Player not in queue")
    return {"status": "left"}

@app.get("/queue/status", response_model=QueueStatusResponse)
@limiter.limit("30/minute")
async def queue_status(
    request: Request,
    player_id: str,
    auth: dict = Depends(verify_token)
):
    status = queue.get_queue_status(player_id)
    return QueueStatusResponse(**status)

@app.post("/match/accept")
@limiter.limit("10/minute")
async def accept_match(
    request: Request,
    accept_req: MatchAcceptRequest,
    auth: dict = Depends(verify_token)
):
    result = queue.accept_match(accept_req.match_id, accept_req.player_id, accept_req.accept)
    if not result:
        # Could be declined or not all responded yet
        # We'll return a generic response
        return {"status": "processed"}
    return {"status": "match_confirmed"}

@app.post("/match/result", response_model=MatchResultResponse)
@limiter.limit("5/minute")
async def match_result(
    request: Request,
    result_req: MatchResultRequest,
    auth: dict = Depends(verify_token)
):
    try:
        updated = queue.record_match_result(result_req.match_id, result_req.winner_team, result_req.scores)
        return MatchResultResponse(updated_elo=updated)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.get("/health")
async def health():
    return {"status": "ok"}

# Background task to run matchmaking periodically
import asyncio
from fastapi.concurrency import run_in_threadpool

async def matchmaking_loop():
    while True:
        await run_in_threadpool(queue.find_matches)
        await asyncio.sleep(5)  # every 5 seconds

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(matchmaking_loop())