"""Core Gameplay package for Snake Eater Arcade Deck.

Exposes the primary game engine, models, and scoring utilities.
"""

from .engine import GameEngine, create_game
from .models import (
    DEFAULT_CONFIG,
    Direction,
    GameConfig,
    GameState,
    GameStatus,
    Point,
    PowerUp,
    PowerUpType,
)
from .scoring import Scoring

__all__ = [
    "DEFAULT_CONFIG",
    "Direction",
    "GameConfig",
    "GameEngine",
    "GameState",
    "GameStatus",
    "Point",
    "PowerUp",
    "PowerUpType",
    "Scoring",
    "create_game",
]