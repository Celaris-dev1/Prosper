"""FastAPI endpoints for the core gameplay service."""

from __future__ import annotations

from typing import Optional

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

from .models import Direction, GameState
from .services import GameService

app = FastAPI(title="Snake Eater Reborn - Core Gameplay API")
service = GameService()


class NewGameRequest(BaseModel):
    width: int = Field(20, ge=5, le=100, description="Grid width")
    height: int = Field(20, ge=5, le=100, description="Grid height")
    initial_snake_length: int = Field(3, ge=1, le=10, description="Starting snake length")
    win_score: Optional[int] = Field(None, ge=10, description="Score needed to win; if omitted, win by filling board")


class MoveRequest(BaseModel):
    direction: Direction


@app.post("/game/new", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_game(request: NewGameRequest) -> dict:
    """Create a new game and return its initial state."""
    state = service.new_game(
        width=request.width,
        height=request.height,
        initial_snake_length=request.initial_snake_length,
        win_score=request.win_score,
    )
    return state.to_dict()


@app.get("/game/{game_id}", response_model=dict)
def get_game(game_id: str) -> dict:
    """Get the current state of a game."""
    state = service.get_game(game_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return state.to_dict()


@app.post("/game/{game_id}/move", response_model=dict)
def move(game_id: str, request: MoveRequest) -> dict:
    """Apply a move to the game."""
    state = service.move(game_id, request.direction)
    if state is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return state.to_dict()


@app.delete("/game/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_game(game_id: str) -> None:
    """Delete a game."""
    if not service.delete_game(game_id):
        raise HTTPException(status_code=404, detail="Game not found")
    return None