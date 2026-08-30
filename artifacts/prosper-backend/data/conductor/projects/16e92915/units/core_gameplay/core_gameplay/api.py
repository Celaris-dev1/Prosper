"""
Public API for interacting with the game engine.
"""

from __future__ import annotations

from typing import Optional

from .models import Direction, GameConfig, GameState
from .services import GameEngine


class GameAPI:
    """
    High-level interface for starting and controlling a game session.
    """

    def __init__(self, config: Optional[GameConfig] = None) -> None:
        self._engine = GameEngine(config)

    def start_new_game(self) -> GameState:
        """Reset and start a new game, returning the initial state."""
        self._engine.reset()
        return self._engine.get_state()

    def change_direction(self, direction: Direction) -> bool:
        """
        Change the snake's direction.
        Returns True if the change was accepted.
        """
        if not isinstance(direction, Direction):
            raise ValueError("direction must be a Direction enum")
        return self._engine.change_direction(direction)

    def step(self) -> GameState:
        """Advance the game by one tick and return the new state."""
        self._engine.step()
        return self._engine.get_state()

    def get_state(self) -> GameState:
        """Return the current game state."""
        return self._engine.get_state()

    @property
    def is_active(self) -> bool:
        """Whether the game is still running."""
        return self._engine.state.status.value == "active"