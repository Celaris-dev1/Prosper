from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from typing import Optional

from .services import GameService
from .models import Direction, GameState, GameStatus

app = FastAPI(title="Snake Eater Reborn API")

service = GameService()


class MoveRequest(BaseModel):
    direction: Optional[Direction] = None


class SnakeModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    body: list[tuple[int, int]]
    direction: Direction


class FoodModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    position: tuple[int, int]


class GameStateModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    grid_width: int
    grid_height: int
    snake: SnakeModel
    food: FoodModel
    score: int
    status: GameStatus
    moves: int


class GameResponse(BaseModel):
    game_id: str
    state: GameStateModel


@app.post("/game/start", response_model=GameResponse)
def start_game():
    game_id = service.create_game()
    state = service.get_game(game_id)
    return GameResponse(game_id=game_id, state=state)


@app.post("/game/{game_id}/move", response_model=GameResponse)
def move(game_id: str, request: MoveRequest):
    try:
        state = service.move(game_id, request.direction)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found")
    return GameResponse(game_id=game_id, state=state)


@app.get("/game/{game_id}/state", response_model=GameResponse)
def get_state(game_id: str):
    state = service.get_game(game_id)
    if not state:
        raise HTTPException(status_code=404, detail="Game not found")
    return GameResponse(game_id=game_id, state=state)