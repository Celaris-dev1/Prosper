"""FastAPI endpoints for the Fruit Catch game service."""

from __future__ import annotations

from typing import Dict, Optional

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, conint, confloat

from .models import PlayerAction
from .services import GameEngine

app = FastAPI(title="Fruit Catch v2 - Core Gameplay", version="1.0.0")

# In-memory game store (for demo; replace with persistent storage in production)
_games: Dict[str, GameEngine] = {}


class StartGameRequest(BaseModel):
    width: confloat(gt=0, le=10000) = 800.0
    height: confloat(gt=0, le=10000) = 600.0
    basket_width: confloat(gt=0, le=1000) = 100.0
    basket_height: confloat(gt=0, le=100) = 20.0
    basket_speed: confloat(gt=0, le=1000) = 300.0
    max_missed_bombs: conint(ge=1, le=10) = 3
    spawn_interval: confloat(gt=0, le=10) = 1.0
    fruit_speed_range: tuple[float, float] = (100.0, 200.0)
    bomb_speed_range: tuple[float, float] = (80.0, 150.0)


class ActionRequest(BaseModel):
    action: PlayerAction


class GameResponse(BaseModel):
    state: dict


@app.post("/game/start", response_model=GameResponse, status_code=status.HTTP_201_CREATED)
def start_game(req: StartGameRequest) -> GameResponse:
    """Create a new game session and return its initial state."""
    engine = GameEngine.create_game(
        width=req.width,
        height=req.height,
        basket_width=req.basket_width,
        basket_height=req.basket_height,
        basket_speed=req.basket_speed,
        max_missed_bombs=req.max_missed_bombs,
        spawn_interval=req.spawn_interval,
        fruit_speed_range=req.fruit_speed_range,
        bomb_speed_range=req.bomb_speed_range,
    )
    _games[engine.state.game_id] = engine
    return GameResponse(state=engine.get_state().to_dict())


@app.post("/game/{game_id}/action", response_model=GameResponse)
def apply_action(game_id: str, req: ActionRequest) -> GameResponse:
    """Apply a player action and return the updated state."""
    engine = _get_engine(game_id)
    # dt is fixed at 1/60 for simplicity; in a real client you'd send dt.
    # We'll use a fixed 1/60 second step.
    engine.update(1 / 60, req.action)
    return GameResponse(state=engine.get_state().to_dict())


@app.get("/game/{game_id}/state", response_model=GameResponse)
def get_state(game_id: str) -> GameResponse:
    """Get the current game state without advancing time."""
    engine = _get_engine(game_id)
    return GameResponse(state=engine.get_state().to_dict())


@app.delete("/game/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_game(game_id: str) -> None:
    """Delete a game session."""
    if game_id not in _games:
        raise HTTPException(status_code=404, detail="Game not found")
    del _games[game_id]


def _get_engine(game_id: str) -> GameEngine:
    """Retrieve a game engine by ID or raise 404."""
    engine = _games.get(game_id)
    if engine is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return engine