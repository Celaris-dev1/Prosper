"""FastAPI endpoints for the Snake Eater Reborn game."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query, status
from pydantic import BaseModel, Field

from .models import Direction, GameState
from .services import GameService

app = FastAPI(title="Snake Eater Reborn API", version="1.0.0")
service = GameService()


class CreateGameRequest(BaseModel):
    width: int = Field(20, ge=5, le=100, description="Board width")
    height: int = Field(20, ge=5, le=100, description="Board height")


class MoveRequest(BaseModel):
    direction: Direction = Field(..., description="Movement direction")


class GameResponse(BaseModel):
    game_id: str
    width: int
    height: int
    snake: dict
    food: dict
    score: int
    status: str
    moves: int


def _to_response(state: GameState) -> GameResponse:
    return GameResponse(**state.to_dict())


@app.post("/game", response_model=GameResponse, status_code=status.HTTP_201_CREATED)
def create_game(request: CreateGameRequest) -> GameResponse:
    """Create a new game."""
    state = service.create_game(request.width, request.height)
    return _to_response(state)


@app.get("/game/{game_id}", response_model=GameResponse)
def get_game(game_id: str) -> GameResponse:
    """Get the current state of a game."""
    state = service.get_game(game_id)
    if not state:
        raise HTTPException(status_code=404, detail="Game not found")
    return _to_response(state)


@app.post("/game/{game_id}/move", response_model=GameResponse)
def move_snake(game_id: str, request: MoveRequest) -> GameResponse:
    """Move the snake in the given direction."""
    try:
        state = service.move(game_id, request.direction)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return _to_response(state)


@app.delete("/game/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_game(game_id: str) -> None:
    """Delete a game."""
    if not service.delete_game(game_id):
        raise HTTPException(status_code=404, detail="Game not found")
    return None