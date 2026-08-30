"""
FastAPI application entry point for the Game API Service.
"""
import os
import re
from typing import Dict, List, Optional
from fastapi import FastAPI, APIRouter, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, conint

# The FastAPI app is created at the END of this module (after `router` is
# defined) because the generator emitted a single-file service.
# --- (concatenated module boundary) ---
"""
Pydantic models for request/response validation.
"""
from pydantic import BaseModel, Field, conint
from typing import List, Optional

class Position(BaseModel):
    x: conint(ge=0, le=100) = Field(..., description="X coordinate")
    y: conint(ge=0, le=100) = Field(..., description="Y coordinate")

class MoveRequest(BaseModel):
    direction: str = Field(..., pattern="^(up|down|left|right)$")
    steps: conint(ge=1, le=5) = Field(1, description="Number of steps")

class CollectRequest(BaseModel):
    coin_id: int = Field(..., gt=0)

class GameStateResponse(BaseModel):
    x: int
    y: int
    score: int
    collected_coins: List[int]
    remaining_coins: int
    completed: bool

class ScoreResponse(BaseModel):
    score: int
    collected_coins: List[int]
    completed: bool

class ResetResponse(BaseModel):
    message: str
    state: GameStateResponse
# --- (concatenated module boundary) ---
"""
Input sanitisation and validation helpers.
"""
import re
from fastapi import HTTPException

def sanitise_direction(value: str) -> str:
    """Ensure direction is one of the allowed values."""
    if value not in {"up", "down", "left", "right"}:
        raise HTTPException(status_code=400, detail="Invalid direction")
    return value

def sanitise_steps(value: int) -> int:
    """Ensure steps are within acceptable range."""
    if not 1 <= value <= 5:
        raise HTTPException(status_code=400, detail="Steps must be between 1 and 5")
    return value

def sanitise_coin_id(value: int) -> int:
    """Ensure coin ID is positive."""
    if value <= 0:
        raise HTTPException(status_code=400, detail="Coin ID must be positive")
    return value

def sanitise_coordinates(x: int, y: int) -> tuple:
    """Ensure coordinates are within world bounds."""
    if not (0 <= x <= 100 and 0 <= y <= 100):
        raise HTTPException(status_code=400, detail="Coordinates out of bounds")
    return x, y
# --- (concatenated module boundary) ---
"""
Business logic for game operations, using parameterised SQL queries.
"""
import json
import sqlite3
from fastapi import HTTPException

DB_PATH = os.getenv("DATABASE_PATH", "game.db")

_INIT_SQL = """
CREATE TABLE IF NOT EXISTS game_state (
    user_id INTEGER PRIMARY KEY,
    x INTEGER NOT NULL DEFAULT 0,
    y INTEGER NOT NULL DEFAULT 0,
    score INTEGER NOT NULL DEFAULT 0,
    collected_coins TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS coins (
    id INTEGER PRIMARY KEY,
    x INTEGER NOT NULL DEFAULT 0,
    y INTEGER NOT NULL DEFAULT 0,
    collected_by TEXT
);
INSERT OR IGNORE INTO coins (id, x, y) VALUES (1, 5, 5), (2, 8, 3), (3, 3, 7);
"""

def get_db():
    """Create a database connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # Ensure schema exists (the integration_pass never shipped db/schema.sql).
    try:
        conn.execute("SELECT 1 FROM game_state LIMIT 1").fetchone()
    except sqlite3.OperationalError:
        conn.executescript(_INIT_SQL)
        conn.commit()
    return conn

def get_or_create_game_state(user_id: int):
    """Retrieve or initialise the user's game state."""
    conn = get_db()
    try:
        cursor = conn.execute(
            "SELECT * FROM game_state WHERE user_id = ?",
            (user_id,)
        )
        row = cursor.fetchone()
        if row is None:
            # Initialise with default position and empty collected coins
            conn.execute(
                "INSERT INTO game_state (user_id, x, y, score, collected_coins) VALUES (?, ?, ?, ?, ?)",
                (user_id, 0, 0, 0, json.dumps([]))
            )
            conn.commit()
            return {"x": 0, "y": 0, "score": 0, "collected_coins": []}
        return {
            "x": row["x"],
            "y": row["y"],
            "score": row["score"],
            "collected_coins": json.loads(row["collected_coins"])
        }
    finally:
        conn.close()

def get_game_state(user_id: int) -> dict:
    """Return game state with additional coin information."""
    state = get_or_create_game_state(user_id)
    conn = get_db()
    try:
        # Count total coins and remaining
        total = conn.execute("SELECT COUNT(*) FROM coins").fetchone()[0]
        remaining = total - len(state["collected_coins"])
        state["remaining_coins"] = remaining
        state["completed"] = remaining == 0
        return state
    finally:
        conn.close()

def move_player(user_id: int, direction: str, steps: int) -> dict:
    """Move the player and return updated state."""
    direction = sanitise_direction(direction)
    steps = sanitise_steps(steps)
    state = get_or_create_game_state(user_id)
    x, y = state["x"], state["y"]
    if direction == "up":
        y = max(0, y - steps)
    elif direction == "down":
        y = min(100, y + steps)
    elif direction == "left":
        x = max(0, x - steps)
    elif direction == "right":
        x = min(100, x + steps)
    x, y = sanitise_coordinates(x, y)
    conn = get_db()
    try:
        conn.execute(
            "UPDATE game_state SET x = ?, y = ? WHERE user_id = ?",
            (x, y, user_id)
        )
        conn.commit()
    finally:
        conn.close()
    return get_game_state(user_id)

def collect_coin(user_id: int, coin_id: int) -> dict:
    """Collect a coin if it exists and hasn't been collected yet."""
    coin_id = sanitise_coin_id(coin_id)
    state = get_or_create_game_state(user_id)
    collected = state["collected_coins"]
    if coin_id in collected:
        raise HTTPException(status_code=409, detail="Coin already collected")
    conn = get_db()
    try:
        # Verify coin exists
        coin = conn.execute("SELECT id FROM coins WHERE id = ?", (coin_id,)).fetchone()
        if coin is None:
            raise HTTPException(status_code=404, detail="Coin not found")
        # Update collected coins and score
        collected.append(coin_id)
        conn.execute(
            "UPDATE game_state SET score = ?, collected_coins = ? WHERE user_id = ?",
            (len(collected), json.dumps(collected), user_id)
        )
        conn.commit()
    finally:
        conn.close()
    return get_game_state(user_id)

def get_score(user_id: int) -> dict:
    """Return the user's score."""
    state = get_game_state(user_id)
    return {
        "score": state["score"],
        "collected_coins": state["collected_coins"],
        "completed": state["completed"]
    }

def reset_game(user_id: int) -> dict:
    """Reset the user's game state."""
    conn = get_db()
    try:
        conn.execute(
            "UPDATE game_state SET x = 0, y = 0, score = 0, collected_coins = ? WHERE user_id = ?",
            (json.dumps([]), user_id)
        )
        conn.commit()
    finally:
        conn.close()
    return get_game_state(user_id)
# --- (concatenated module boundary) ---
"""
API routes for the game service.
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict
# NOTE: MoveRequest, CollectRequest, GameStateResponse, ScoreResponse, ResetResponse
# and helper services are all defined earlier in THIS module (the generator emitted a
# single-file service), so no cross-module import is needed here.
# Import auth dependency from auth-service (provided by the auth unit)
try:
    from auth.middleware import get_current_user
except ImportError:
    # Fallback for development/testing: returns a mock user id
    async def get_current_user():
        return 1

router = APIRouter()

@router.get("/state", response_model=GameStateResponse)
async def read_game_state(user_id: int = Depends(get_current_user)):
    """Retrieve the current game state for the authenticated user."""
    state = get_game_state(user_id)
    # Ensure the response matches the model exactly
    return GameStateResponse(**state)

@router.post("/move", response_model=GameStateResponse)
async def move(request: MoveRequest, user_id: int = Depends(get_current_user)):
    """Move the player in a direction."""
    state = move_player(user_id, request.direction, request.steps)
    return GameStateResponse(**state)

@router.post("/collect", response_model=GameStateResponse)
async def collect(request: CollectRequest, user_id: int = Depends(get_current_user)):
    """Collect a coin by its ID."""
    state = collect_coin(user_id, request.coin_id)
    return GameStateResponse(**state)

@router.get("/score", response_model=ScoreResponse)
async def read_score(user_id: int = Depends(get_current_user)):
    """Get the user's current score."""
    score = get_score(user_id)
    return ScoreResponse(**score)

@router.post("/reset", response_model=ResetResponse)
async def reset(user_id: int = Depends(get_current_user)):
    """Reset the user's game state."""
    state = reset_game(user_id)
    return ResetResponse(message="Game reset", state=GameStateResponse(**state))

# ── App assembly (moved to end so `router` exists first) ──────────────────
app = FastAPI(title="Game API Service", version="1.0.0")

# CORS configuration (inherited from auth-service's security schema but applied here for direct access)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:8080").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/game")
