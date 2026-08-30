"""Service layer for managing powerups."""

from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from .models import PowerUp, PowerUpType


class PowerUpService:
    """Handles spawning, applying, and expiring powerups."""

    def __init__(self, grid_width: int, grid_height: int) -> None:
        """Initialize the service with grid dimensions.

        Args:
            grid_width: Width of the game grid (positive int).
            grid_height: Height of the game grid (positive int).

        Raises:
            ValueError: If dimensions are not positive integers.
        """
        if not isinstance(grid_width, int) or grid_width <= 0:
            raise ValueError("grid_width must be a positive integer")
        if not isinstance(grid_height, int) or grid_height <= 0:
            raise ValueError("grid_height must be a positive integer")
        self._grid_width = grid_width
        self._grid_height = grid_height
        self._powerups: Dict[str, PowerUp] = {}

    def spawn_powerup(
        self,
        position: Optional[Tuple[int, int]] = None,
        type: Optional[PowerUpType] = None,
        duration: Optional[float] = None,
    ) -> PowerUp:
        """Spawn a new powerup at a random or given position.

        Args:
            position: Optional (x, y) tuple. If None, a random free position is chosen.
            type: Optional PowerUpType. If None, a random type is chosen.
            duration: Optional effect duration in seconds.

        Returns:
            The newly created PowerUp instance.

        Raises:
            ValueError: If position is invalid or out of bounds.
        """
        if position is None:
            position = self._random_position()
        else:
            self._validate_position(position)

        if type is None:
            type = random.choice(list(PowerUpType))
        elif not isinstance(type, PowerUpType):
            raise ValueError("type must be a PowerUpType")

        powerup = PowerUp(position=position, type=type, duration=duration)
        self._powerups[powerup.id] = powerup
        return powerup

    def apply_powerup(self, powerup_id: str, snake: object) -> None:
        """Apply a powerup's effect to a snake.

        Args:
            powerup_id: ID of the powerup to apply.
            snake: The snake object; must have attributes:
                - grow() method to increase length
                - speed (float) to adjust
                - shield (bool) to set

        Raises:
            KeyError: If powerup_id does not exist.
            ValueError: If powerup is not active.
        """
        powerup = self._get_powerup(powerup_id)
        if not powerup.active:
            raise ValueError("Powerup is not active")

        if powerup.type == PowerUpType.GROW:
            if not hasattr(snake, "grow"):
                raise AttributeError("Snake must have a grow() method")
            snake.grow()
        elif powerup.type == PowerUpType.SLOW:
            if not hasattr(snake, "speed"):
                raise AttributeError("Snake must have a speed attribute")
            snake.speed = max(0.1, snake.speed * 0.5)  # halve speed, min 0.1
        elif powerup.type == PowerUpType.SHIELD:
            if not hasattr(snake, "shield"):
                raise AttributeError("Snake must have a shield attribute")
            snake.shield = True

        # Mark as inactive after application
        powerup.active = False

    def remove_powerup(self, powerup_id: str) -> None:
        """Remove a powerup from the service.

        Args:
            powerup_id: ID of the powerup to remove.

        Raises:
            KeyError: If powerup_id does not exist.
        """
        if powerup_id not in self._powerups:
            raise KeyError(f"Powerup {powerup_id} not found")
        del self._powerups[powerup_id]

    def get_active_powerups(self) -> List[PowerUp]:
        """Return all currently active powerups.

        Returns:
            List of active PowerUp instances.
        """
        return [p for p in self._powerups.values() if p.active]

    def update(self, dt: float) -> None:
        """Update powerup states, expiring those whose duration has elapsed.

        Args:
            dt: Time delta in seconds (positive float).
        """
        if not isinstance(dt, (int, float)) or dt < 0:
            raise ValueError("dt must be a non-negative number")
        now = datetime.now(timezone.utc)
        expired_ids = []
        for pid, powerup in self._powerups.items():
            if powerup.duration is not None and powerup.active:
                elapsed = (now - powerup.created_at).total_seconds()
                if elapsed >= powerup.duration:
                    powerup.active = False
                    expired_ids.append(pid)
        # Optionally remove expired powerups from the dict
        for pid in expired_ids:
            del self._powerups[pid]

    def _get_powerup(self, powerup_id: str) -> PowerUp:
        """Retrieve a powerup by ID.

        Raises:
            KeyError: If not found.
        """
        if powerup_id not in self._powerups:
            raise KeyError(f"Powerup {powerup_id} not found")
        return self._powerups[powerup_id]

    def _validate_position(self, position: Tuple[int, int]) -> None:
        """Validate that a position is within grid bounds."""
        if not isinstance(position, tuple) or len(position) != 2:
            raise ValueError("position must be a tuple of (x, y)")
        x, y = position
        if not isinstance(x, int) or not isinstance(y, int):
            raise ValueError("position coordinates must be integers")
        if x < 0 or x >= self._grid_width or y < 0 or y >= self._grid_height:
            raise ValueError("position out of grid bounds")

    def _random_position(self) -> Tuple[int, int]:
        """Generate a random position within the grid."""
        return (
            random.randint(0, self._grid_width - 1),
            random.randint(0, self._grid_height - 1),
        )