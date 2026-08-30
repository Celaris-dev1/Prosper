"""ScoreManager: tracks score, speed, and food count with validation and clamping."""

from typing import Dict, Union

# Python's safe integer equivalent to Number.MAX_SAFE_INTEGER
MAX_SAFE_INTEGER = 2**53 - 1


class ScoreManager:
    """Manages score, food count, and speed with bounds and validation."""

    def __init__(
        self,
        initial_speed: float = 1.0,
        speed_increment: float = 0.1,
        speed_floor: float = 1.0,
        speed_ceiling: float = 10.0,
        points_per_food: int = 10,
        foods_per_speed_up: int = 5,
    ) -> None:
        """Initialize with configurable parameters.

        Args:
            initial_speed: Starting speed value.
            speed_increment: Speed added per speed-up threshold.
            speed_floor: Minimum allowed speed.
            speed_ceiling: Maximum allowed speed.
            points_per_food: Points awarded per food eaten.
            foods_per_speed_up: Number of foods needed to trigger a speed-up.
        """
        self._initial_speed = float(initial_speed)
        self._speed_increment = float(speed_increment)
        self._speed_floor = float(speed_floor)
        self._speed_ceiling = float(speed_ceiling)
        self._points_per_food = int(points_per_food)
        self._foods_per_speed_up = int(foods_per_speed_up)

        # Validate configuration
        if self._speed_floor < 0:
            raise ValueError("speed_floor must be non-negative")
        if self._speed_ceiling < self._speed_floor:
            raise ValueError("speed_ceiling must be >= speed_floor")
        if self._points_per_food < 0:
            raise ValueError("points_per_food must be non-negative")
        if self._foods_per_speed_up <= 0:
            raise ValueError("foods_per_speed_up must be positive")

        self.reset()

    def reset(self) -> None:
        """Reset score, food count, and speed to initial values."""
        self._score = 0
        self._foods_eaten = 0
        self._speed = self._initial_speed

    def add_food(self) -> Dict[str, Union[int, float]]:
        """Register one food eaten.

        Increments score and food count, checks speed-up threshold,
        and returns the updated state.

        Returns:
            Dict with 'score', 'foods_eaten', and 'speed'.
        """
        self._foods_eaten += 1
        self._score += self._points_per_food
        self._validate_score()
        self._maybe_speed_up()
        return self.get_state()

    def _maybe_speed_up(self) -> None:
        """Increase speed if food count crosses a multiple of the threshold."""
        if self._foods_eaten % self._foods_per_speed_up == 0:
            new_speed = self._speed + self._speed_increment
            self._speed = min(new_speed, self._speed_ceiling)

    def _validate_score(self) -> None:
        """Ensure score is non-negative and clamp to MAX_SAFE_INTEGER."""
        if self._score < 0:
            self._score = 0
        elif self._score > MAX_SAFE_INTEGER:
            self._score = MAX_SAFE_INTEGER

    def get_state(self) -> Dict[str, Union[int, float]]:
        """Return current score, food count, and speed."""
        return {
            "score": self._score,
            "foods_eaten": self._foods_eaten,
            "speed": self._speed,
        }

    @property
    def score(self) -> int:
        return self._score

    @property
    def foods_eaten(self) -> int:
        return self._foods_eaten

    @property
    def speed(self) -> float:
        return self._speed