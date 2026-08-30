"""Handles player dodge mechanics, including invincibility frames."""

from combat_system.constants import DODGE_COOLDOWN, INVINCIBILITY_DURATION
from combat_system.cooldowns import CooldownManager

class DodgeSystem:
    """Manages dodge actions and invincibility frames."""

    def __init__(self) -> None:
        self._cooldown_manager = CooldownManager()
        self._is_invincible: bool = False
        self._invincibility_end: float = 0.0

    def can_dodge(self) -> bool:
        """Check if the player can currently dodge."""
        return not self._cooldown_manager.is_on_cooldown("dodge", DODGE_COOLDOWN)

    def perform_dodge(self) -> bool:
        """Attempt to perform a dodge action.

        Returns:
            True if dodge was successful, False if on cooldown.
        """
        if not self.can_dodge():
            return False
        self._cooldown_manager.start_cooldown("dodge")
        self._start_invincibility()
        return True

    def _start_invincibility(self) -> None:
        """Activate invincibility frames."""
        import time
        self._is_invincible = True
        self._invincibility_end = time.time() + INVINCIBILITY_DURATION

    def is_invincible(self) -> bool:
        """Check if the player is currently invincible."""
        if not self._is_invincible:
            return False
        import time
        if time.time() >= self._invincibility_end:
            self._is_invincible = False
        return self._is_invincible