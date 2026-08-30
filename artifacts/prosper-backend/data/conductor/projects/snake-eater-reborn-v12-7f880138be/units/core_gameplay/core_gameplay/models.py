from enum import Enum
from typing import List
from pydantic import BaseModel, Field


class Direction(str, Enum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


class Position(BaseModel):
    x: int
    y: int


class GameStatus(str, Enum):
    ACTIVE = "active"
    GAME_OVER = "game_over"
    WON = "won"


class GameState(BaseModel):
    game_id: str
    snake: List[Position]  # head first
    food: Position
    score: int
    status: GameStatus
    board_width: int
    board_height: int


class MoveRequest(BaseModel):
    direction: Direction