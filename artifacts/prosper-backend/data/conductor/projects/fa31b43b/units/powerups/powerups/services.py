"""Business logic for powerup management."""

from __future__ import annotations

import time
from typing import Dict, List, Optional

from .models import PowerUp, PowerUpState, PowerUpType


class PowerUpService:
    """In-memory service for managing powerups.

    This service is intentionally simple and stateless across requests.
    In a production environment, this would be backed by a persistent store.
    """

    def __init__(self) -> None:
        """Initialize an empty powerup store."""
        self._powerups: Dict[str, PowerUp] = {}

    def spawn(
        self,
        type: PowerUpType,
        x: int,
        y: int,
        duration: Optional[float] = None,
    ) -> PowerUp:
        """Create a new powerup at the given coordinates.

        Args:
            type: Type of powerup.
            x: X coordinate.
            y: Y coordinate.
            duration: Optional effect duration in seconds.

        Returns:
            The newly created PowerUp instance.
        """
        powerup = PowerUp(type=type, x=x, y=y, duration=duration)
        self._powerups[powerup.id] = powerup
        return powerup

    def get(self, powerup_id: str) -> Optional[PowerUp]:
        """Retrieve a powerup by ID.

        Args:
            powerup_id: Unique identifier.

        Returns:
            The PowerUp if found, else None.
        """
        return self._powerups.get(powerup_id)

    def list_active(self) -> List[PowerUp]:
        """Return all powerups that are currently active.

        Returns:
            List of active PowerUp instances.
        """
        return [p for p in self._powerups.values() if p.state == PowerUpState.ACTIVE]

    def apply(self, powerup_id: str) -> PowerUp:
        """Mark a powerup as consumed (applied to the snake).

        Args:
            powerup_id: Unique identifier.

        Returns:
            The updated PowerUp.

        Raises:
            KeyError: If the powerup does not exist.
            ValueError: If the powerup is not in ACTIVE state.
        """
        powerup = self._get_or_raise(powerup_id)
        if powerup.state != PowerUpState.ACTIVE:
            raise ValueError(f"Powerup {powerup_id} is not active")
        powerup.state = PowerUpState.CONSUMED
        return powerup

    def expire(self, powerup_id: str) -> PowerUp:
        """Mark a powerup as expired (effect duration ended).

        Args:
            powerup_id: Unique identifier.

        Returns:
            The updated PowerUp.

        Raises:
            KeyError: If the powerup does not exist.
            ValueError: If the powerup is not in ACTIVE state.
        """
        powerup = self._get_or_raise(powerup_id)
        if powerup.state != PowerUpState.ACTIVE:
            raise ValueError(f"Powerup {powerup_id} is not active")
        powerup.state = PowerUpState.EXPIRED
        return powerup

    def cleanup_expired(self) -> int:
        """Automatically expire powerups whose duration has passed.

        Returns:
            Number of powerups expired.
        """
        now = time.time()
        expired_ids = [
            pid
            for pid, p in self._powerups.items()
            if p.state == PowerUpState.ACTIVE
            and p.expires_at is not None
            and p.expires_at <= now
        ]
        for pid in expired_ids:
            self._powerups[pid].state = PowerUpState.EXPIRED
        return len(expired_ids)

    def _get_or_raise(self, powerup_id: str) -> PowerUp:
        """Retrieve a powerup or raise KeyError.

        Args:
            powerup_id: Unique identifier.

        Returns:
            The PowerUp instance.

        Raises:
            KeyError: If not found.
        """
        if powerup_id not in self._powerups:
            raise KeyError(f"Powerup {powerup_id} not found")
        return self._powerups[powerup_id]