import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from .models import JoinQueueRequest, LeaveQueueRequest, QueueStatusResponse, MatchResponse
from .matchmaker import Matchmaker
from .config import settings

# Rate limiter (simple in-memory; for production use Redis)
limiter = Limiter(key_func=get_remote_address)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start background matchmaking loop
    task = asyncio.create_task(matchmaking_loop())
    yield
    task.cancel()

app = FastAPI(title="Matchmaking Service", version="0.1.0", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS (adjust in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency for auth (placeholder - real verification should call auth_server)
async def get_current_player(request: Request):
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid token")
    # TODO: Verify token with auth_server
    # For now, extract player_id from token (mock)
    token = auth_header.split(" ")[1]
    # In real implementation, decode JWT and get player_id
    # We'll assume token is the player_id for testing
    return token

matchmaker = Matchmaker()

async def matchmaking_loop():
    while True:
        await asyncio.sleep(settings.matchmaking_interval)
        matches = matchmaker.find_matches()
        # In real implementation, notify world_server about matches
        if matches:
            print(f"Formed {len(matches)} matches")

@app.post("/queue/join", response_model=dict, dependencies=[Depends(limiter.limit("10/minute"))])
async def join_queue(req: JoinQueueRequest, player_id: str = Depends(get_current_player)):
    # Ensure player_id matches token (in real auth)
    if player_id != req.player_id:
        raise HTTPException(status_code=403, detail="Player ID mismatch")
    success = matchmaker.join_queue(req.player_id, req.region, req.elo, req.party_id)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to join queue")
    return {"status": "joined"}

@app.post("/queue/leave", response_model=dict, dependencies=[Depends(limiter.limit("10/minute"))])
async def leave_queue(req: LeaveQueueRequest, player_id: str = Depends(get_current_player)):
    if player_id != req.player_id:
        raise HTTPException(status_code=403, detail="Player ID mismatch")
    success = matchmaker.leave_queue(req.player_id)
    if not success:
        raise HTTPException(status_code=404, detail="Player not in queue")
    return {"status": "left"}

@app.get("/queue/status/{player_id}", response_model=QueueStatusResponse, dependencies=[Depends(limiter.limit("30/minute"))])
async def queue_status(player_id: str, current_player: str = Depends(get_current_player)):
    if player_id != current_player:
        raise HTTPException(status_code=403, detail="Cannot view other player's status")
    status = matchmaker.get_queue_status(player_id)
    if not status:
        raise HTTPException(status_code=404, detail="Player not found")
    return QueueStatusResponse(**status)

@app.get("/match/{match_id}", response_model=MatchResponse, dependencies=[Depends(limiter.limit("30/minute"))])
async def get_match(match_id: str, current_player: str = Depends(get_current_player)):
    match = matchmaker.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    # Only allow participants to view
    if current_player not in match["players"]:
        raise HTTPException(status_code=403, detail="Not a participant")
    return MatchResponse(**match)

# Health check
@app.get("/health")
async def health():
    return {"status": "ok"}