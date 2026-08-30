"""Core gameplay package for Fruit Catch v2.

Exposes the public API for the game engine and models.
"""

from .models import GameState, Fruit, Bomb, PlayerAction
from .services import GameEngine
from .api import app

__all__ = ["GameState", "Fruit", "Bomb", "PlayerAction", "GameEngine", "app"]