from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .models import Direction
from .services import GameManager

router = APIRouter(prefix="/api/games", tags=["games"])

manager = GameManager()


class CreateGameRequest(BaseModel):
    width: int = Field(20, ge=5, le=100)
    height: int = Field(20, ge=5, le=100)
    initial_length: int = Field(3, ge=1, le=10)


class DirectionRequest(BaseModel):
    direction: Direction


@router.post("")
def create_game(req: CreateGameRequest):
    game_id = f"game_{len(manager.list_games()) + 1}"
    game = manager.create_game(game_id, req.width, req.height, req.initial_length)
    return {"game_id": game_id, "state": game.to_dict()}


@router.get("/{game_id}")
def get_game(game_id: str):
    game = manager.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    return game.to_dict()


@router.post("/{game_id}/tick")
def tick_game(game_id: str):
    game = manager.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    game.tick()
    return game.to_dict()


@router.post("/{game_id}/direction")
def change_direction(game_id: str, req: DirectionRequest):
    game = manager.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")
    game.change_direction(req.direction)
    return game.to_dict()


@router.delete("/{game_id}")
def delete_game(game_id: str):
    manager.delete_game(game_id)
    return {"status": "deleted"}