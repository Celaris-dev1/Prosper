class LevelManager:
    """Manages the current level and validates level numbers."""

    DEFAULT_DURATION = 60  # seconds per level

    def __init__(self, initial_level: int = 1) -> None:
        self._level = self._validate_level(initial_level)

    @staticmethod
    def _validate_level(level: int) -> int:
        if not isinstance(level, int) or level < 1:
            raise ValueError("Level must be a positive integer")
        return level

    @property
    def level(self) -> int:
        return self._level

    def set_level(self, level: int) -> None:
        """Set the current level, validating the input."""
        self._level = self._validate_level(level)

    def next_level(self) -> int:
        """Advance to the next level and return it."""
        self._level += 1
        return self._level

    def get_duration(self) -> int:
        """Return the duration for the current level (constant for now)."""
        return self.DEFAULT_DURATION

    def get_difficulty_factor(self) -> float:
        """Return a difficulty multiplier that increases with level."""
        return 1.0 + (self._level - 1) * 0.1