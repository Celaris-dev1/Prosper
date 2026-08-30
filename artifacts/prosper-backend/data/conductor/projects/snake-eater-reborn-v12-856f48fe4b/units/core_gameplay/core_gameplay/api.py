"""FastAPI endpoints for the Snake Eater Reborn game."""
from __future__ import annotations

from typing import Optional

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

from .models import Direction, GameConfig, GameState
from .services import GameService

app = FastAPI(title="Snake Eater Reborn API", version="1.0.0")

# In-memory service instance (would be replaced with a proper store in production)
service = GameService()


class CreateGameRequest(BaseModel):
    """Request body for creating a new game."""
    board_width: int = Field(20, ge=5, le=100, description="Board width")
    board_height: int = Field(20, ge=5, le=100, description="Board height")
    initial_snake_length: int = Field(3, ge=1, le=100, description="Initial snake length")
    initial_direction: Direction = Field(Direction.RIGHT, description="Starting direction")
    win_length: Optional[int] = Field(None, ge=1, description="Length to win (default: fill board)")


class MoveRequest(BaseModel):
    """Request body for a move."""
    direction: Direction = Field(..., description="Direction to move")


@app.post(
    "/game/start",
    response_model=GameState,
    status_code=status.HTTP_201_CREATED,
    summary="Start a new game",
)
def start_game(request: CreateGameRequest) -> GameState:
    """Create a new game with the given configuration."""
    config = GameConfig(
        board_width=request.board_width,
        board_height=request.board_height,
        initial_snake_length=request.initial_snake_length,
        initial_direction=request.initial_direction,
        win_length=request.win_length,
    )
    return service.create_game(config)


@app.get(
    "/game/{game_id}",
    response_model=GameState,
    summary="Get game state",
)
def get_game(game_id: str) -> GameState:
    """Retrieve the current state of a game."""
    game = service.get_game(game_id)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return game


@app.post(
    "/game/{game_id}/move",
    response_model=GameState,
    summary="Make a move",
)
def make_move(game_id: str, request: MoveRequest) -> GameState:
    """Process a move for the given game."""
    game = service.move(game_id, request.direction)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return game


@app.delete(
    "/game/{game_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a game",
)
def delete_game(game_id: str) -> None:
    """Remove a game from the store."""
    if not service.delete_game(game_id):
        raise HTTPException(status_code=404, detail="Game not found")
    return None