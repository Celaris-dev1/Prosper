import os
import time
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException, Depends, Header
from models import PlayerState, AttackRequest, AttackResponse, HealRequest, HealResponse
from combat_logic import calculate_damage, apply_damage, heal_player, is_alive

app = FastAPI(title="Combat Service", version="1.0.0")

# In-memory store for player states (prototype)
player_store: Dict[str, PlayerState] = {}

# Simple rate limiting: token bucket per API key
RATE_LIMIT = 10  # requests per minute
rate_limit_store: Dict[str, list] = {}  # api_key -> list of timestamps

def get_api_key(x_api_key: Optional[str] = Header(None)) -> str:
    expected_key = os.getenv("COMBAT_API_KEY", "dev-key")
    if x_api_key is None or x_api_key != expected_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return x_api_key

def rate_limit(api_key: str):
    now = time.time()
    timestamps = rate_limit_store.get(api_key, [])
    # Remove timestamps older than 60 seconds
    timestamps = [t for t in timestamps if now - t < 60]
    if len(timestamps) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    timestamps.append(now)
    rate_limit_store[api_key] = timestamps

def get_player(player_id: str) -> PlayerState:
    if player_id not in player_store:
        raise HTTPException(status_code=404, detail="Player not found")
    return player_store[player_id]

@app.post("/combat/attack", response_model=AttackResponse)
async def attack(attack_req: AttackRequest, api_key: str = Depends(get_api_key)):
    rate_limit(api_key)
    attacker = get_player(attack_req.attacker_id)
    defender = get_player(attack_req.defender_id)
    if not is_alive(attacker):
        raise HTTPException(status_code=400, detail="Attacker is dead")
    if not is_alive(defender):
        raise HTTPException(status_code=400, detail="Defender is already dead")
    damage = calculate_damage(attacker, defender, attack_req.weapon_power)
    new_defender = apply_damage(defender, damage)
    player_store[defender.player_id] = new_defender
    return AttackResponse(
        attacker_id=attacker.player_id,
        defender_id=defender.player_id,
        damage_dealt=damage,
        defender_health_after=new_defender.health,
        defender_alive=is_alive(new_defender)
    )

@app.post("/combat/heal", response_model=HealResponse)
async def heal(heal_req: HealRequest, api_key: str = Depends(get_api_key)):
    rate_limit(api_key)
    player = get_player(heal_req.player_id)
    if not is_alive(player):
        raise HTTPException(status_code=400, detail="Cannot heal a dead player")
    new_player = heal_player(player, heal_req.heal_amount)
    player_store[player.player_id] = new_player
    return HealResponse(player_id=player.player_id, health_after=new_player.health)

@app.get("/combat/status/{player_id}", response_model=PlayerState)
async def get_status(player_id: str, api_key: str = Depends(get_api_key)):
    rate_limit(api_key)
    return get_player(player_id)

@app.post("/combat/register", response_model=PlayerState)
async def register_player(player: PlayerState, api_key: str = Depends(get_api_key)):
    rate_limit(api_key)
    if player.player_id in player_store:
        raise HTTPException(status_code=400, detail="Player already exists")
    player_store[player.player_id] = player
    return player