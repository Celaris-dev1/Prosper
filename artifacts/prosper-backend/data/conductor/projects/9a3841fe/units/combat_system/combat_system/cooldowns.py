"""Manages cooldown timers for combat actions (e.g., dodge)."""

import time

class CooldownManager:
    """Tracks cooldowns for game actions with server-side validation support."""

    def __init__(self) -> None:
        self._cooldowns: dict[str, float] = {}

    def is_on_cooldown(self, action: str, cooldown_duration: float) -> bool:
        """Check if an action is currently on cooldown.

        Args:
            action: Unique identifier for the action (e.g., 'dodge').
            cooldown_duration: Total cooldown time in seconds.

        Returns:
            True if the action cannot be performed yet.
        """
        last_used = self._cooldowns.get(action, 0.0)
        return (time.time() - last_used) < cooldown_duration

    def start_cooldown(self, action: str) -> None:
        """Start or reset a cooldown for an action."""
        self._cooldowns[action] = time.time()

    def remaining_cooldown(self, action: str, cooldown_duration: float) -> float:
        """Get remaining cooldown time for an action.

        Args:
            action: Unique identifier for the action.
            cooldown_duration: Total cooldown time in seconds.

        Returns:
            Remaining time in seconds (0.0 if not on cooldown).
        """
        last_used = self._cooldowns.get(action, 0.0)
        elapsed = time.time() - last_used
        return max(0.0, cooldown_duration - elapsed)