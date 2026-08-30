import os
import time
from typing import Dict, List

from fastapi import Depends, FastAPI, Header, HTTPException, Request

from .matchmaker import Matchmaker
from .models import MatchStatusResponse, PlayerJoinRequest, PlayerJoinResponse

app = FastAPI(title="Matchmaking Service", version="1.0.0")

# Configuration
API_KEY = os.getenv("MATCHMAKING_API_KEY", "dev-key-change-me")  # Override in production
WORLDS = [
    {"id": "world-1", "capacity": 10, "region": "us-east"},
    {"id": "world-2", "capacity": 10, "region": "eu-west"},
    {"id": "world-3", "capacity": 10, "region": "ap-south"},
]

matchmaker = Matchmaker(worlds=WORLDS)

# Simple in-memory rate limiting
RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX = 10  # requests per window
rate_limit_store: Dict[str, List[float]] = {}


def check_rate_limit(client_ip: str):
    now = time.time()
    timestamps = rate_limit_store.get(client_ip, [])
    timestamps = [t for t in timestamps if now - t < RATE_LIMIT_WINDOW]
    if len(timestamps) >= RATE_LIMIT_MAX:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    timestamps.append(now)
    rate_limit_store[client_ip] = timestamps


def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_ip = request.client.host
    check_rate_limit(client_ip)
    response = await call_next(request)
    return response


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post(
    "/matchmaking/join",
    response_model=PlayerJoinResponse,
    dependencies=[Depends(verify_api_key)],
)
async def join_world(req: PlayerJoinRequest):
    return matchmaker.request_join(req)


@app.get(
    "/matchmaking/status/{request_id}",
    response_model=MatchStatusResponse,
    dependencies=[Depends(verify_api_key)],
)
async def get_status(request_id: str):
    status = matchmaker.get_status(request_id)
    if not status:
        raise HTTPException(status_code=404, detail="Request not found")
    return status


@app.delete(
    "/matchmaking/cancel/{request_id}",
    dependencies=[Depends(verify_api_key)],
)
async def cancel_request(request_id: str):
    success = matchmaker.cancel_request(request_id)
    if not success:
        raise HTTPException(status_code=404, detail="Request not found")
    return {"status": "cancelled"}