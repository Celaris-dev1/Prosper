from fastapi import APIRouter, HTTPException, Depends, Header, Request
from typing import Dict
import time
from .combat_service import CombatService
from .models import Combatant, AttackResult

router = APIRouter(prefix="/combat", tags=["combat"])

# In-memory service instance (shared across requests)
combat_service = CombatService()

# Simple rate limiter (token bucket per IP)
class RateLimiter:
    def __init__(self, max_requests: int = 10, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, list] = {}

    def check(self, client_ip: str):
        now = time.time()
        if client_ip not in self.requests:
            self.requests[client_ip] = []
        # Remove old timestamps
        self.requests[client_ip] = [t for t in self.requests[client_ip] if now - t < self.window_seconds]
        if len(self.requests[client_ip]) >= self.max_requests:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        self.requests[client_ip].append(now)

rate_limiter = RateLimiter()

# Demo API key (should be moved to environment variable in production)
API_KEY = "demo-api-key"

def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key

def rate_limit_dependency(request: Request):
    client_ip = request.client.host
    rate_limiter.check(client_ip)

@router.post("/register", response_model=Combatant, dependencies=[Depends(verify_api_key), Depends(rate_limit_dependency)])
def register_combatant(name: str, max_health: int, attack: int, defense: int, level: int = 1):
    if max_health <= 0 or attack < 0 or defense < 0 or level < 1:
        raise HTTPException(status_code=400, detail="Invalid combatant stats")
    combatant = combat_service.register_combatant(name, max_health, attack, defense, level)
    return combatant

@router.post("/attack", response_model=AttackResult, dependencies=[Depends(verify_api_key), Depends(rate_limit_dependency)])
def attack(attacker_id: str, defender_id: str):
    try:
        result = combat_service.attack(attacker_id, defender_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/status/{combatant_id}", response_model=Combatant, dependencies=[Depends(verify_api_key), Depends(rate_limit_dependency)])
def get_status(combatant_id: str):
    combatant = combat_service.get_combatant(combatant_id)
    if not combatant:
        raise HTTPException(status_code=404, detail="Combatant not found")
    return combatant

@router.post("/heal", response_model=int, dependencies=[Depends(verify_api_key), Depends(rate_limit_dependency)])
def heal(combatant_id: str, amount: int):
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Heal amount must be positive")
    try:
        new_health = combat_service.heal(combatant_id, amount)
        return new_health
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

# FastAPI app instance (for running directly or importing)
from fastapi import FastAPI
app = FastAPI()
app.include_router(router)