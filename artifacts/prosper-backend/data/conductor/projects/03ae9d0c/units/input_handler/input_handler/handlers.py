"""Event processing logic: debounce, reversal prevention, multi-key priority."""
import time
from typing import Dict, Optional, Set
from .keys import Direction, opposite, is_valid_direction

class InputEventProcessor:
    """
    Processes raw input events (keyboard/touch) and maintains the current
    direction state with debouncing and reversal prevention.
    """

    def __init__(self, debounce_ms: float = 50.0):
        self.debounce_ms = debounce_ms
        self._held_keys: Dict[str, float] = {}  # key -> last press timestamp
        self._current_direction: Optional[Direction] = None
        self._last_direction: Optional[Direction] = None

    def handle_key_down(self, key: str) -> Optional[Direction]:
        """
        Process a keydown event. Returns the new direction if the key is
        valid and passes debounce/reversal checks, otherwise None.
        """
        direction = self._key_to_direction(key)
        if direction is None:
            return None

        now = time.time() * 1000  # ms
        last_press = self._held_keys.get(key)
        if last_press is not None and (now - last_press) < self.debounce_ms:
            # Debounce: ignore rapid re-presses of the same key
            return None

        self._held_keys[key] = now

        # Reversal prevention: if the new direction is opposite of current,
        # ignore it (unless no current direction).
        if self._current_direction is not None and direction == opposite(self._current_direction):
            return None

        self._last_direction = self._current_direction
        self._current_direction = direction
        return direction

    def handle_key_up(self, key: str) -> None:
        """Remove a key from the held set."""
        self._held_keys.pop(key, None)

    def handle_swipe(self, direction: Direction) -> Optional[Direction]:
        """
        Process a swipe gesture. Applies the same reversal prevention as keys.
        Returns the new direction if accepted, else None.
        """
        if not isinstance(direction, Direction):
            return None
        if self._current_direction is not None and direction == opposite(self._current_direction):
            return None
        self._last_direction = self._current_direction
        self._current_direction = direction
        return direction

    def get_direction(self) -> Optional[Direction]:
        """
        Return the current direction based on the most recently pressed held key.
        If no keys are held, returns None.
        """
        if not self._held_keys:
            return None
        # Find the key with the latest timestamp
        latest_key = max(self._held_keys, key=self._held_keys.get)
        return self._key_to_direction(latest_key)

    def clear(self) -> None:
        """Clear all held keys and reset direction state (e.g., on window blur)."""
        self._held_keys.clear()
        self._current_direction = None
        self._last_direction = None

    def _key_to_direction(self, key: str) -> Optional[Direction]:
        """Map a key string to a Direction, validating against whitelist."""
        from .keys import key_to_direction
        return key_to_direction(key)