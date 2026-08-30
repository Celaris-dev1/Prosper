"""Difficulty scaling manager."""
from __future__ import annotations

from typing import Optional

from .events import DifficultyChangeEvent, EventEmitter
from .score import Score, MAX_SCORE


class DifficultyManager:
    """
    Manages level, speed multiplier, and score progression.

    Difficulty increases based on food eaten and elapsed time.
    Emits DifficultyChangeEvent when level or speed multiplier changes.
    """

    def __init__(
        self,
        base_score_per_food: int = 10,
        level_bonus_per_level: int = 5,
        foods_per_level: int = 5,
        speed_increase_interval_seconds: float = 30.0,
        max_speed_multiplier: float = 2.0,
        speed_increment: float = 0.1,
        initial_score: int = 0,
        event_emitter: Optional[EventEmitter] = None,
    ) -> None:
        # Validate parameters
        if base_score_per_food <= 0:
            raise ValueError("base_score_per_food must be positive")
        if level_bonus_per_level < 0:
            raise ValueError("level_bonus_per_level cannot be negative")
        if foods_per_level <= 0:
            raise ValueError("foods_per_level must be positive")
        if speed_increase_interval_seconds <= 0:
            raise ValueError("speed_increase_interval_seconds must be positive")
        if max_speed_multiplier < 1.0:
            raise ValueError("max_speed_multiplier must be at least 1.0")
        if speed_increment <= 0:
            raise ValueError("speed_increment must be positive")

        self._base_score_per_food = base_score_per_food
        self._level_bonus_per_level = level_bonus_per_level
        self._foods_per_level = foods_per_level
        self._speed_increase_interval_seconds = speed_increase_interval_seconds
        self._max_speed_multiplier = max_speed_multiplier
        self._speed_increment = speed_increment

        self._score = Score(initial_score)
        self._level = 1
        self._food_count = 0
        self._speed_multiplier = 1.0
        self._elapsed_seconds = 0.0
        self._last_speed_increase_time = 0.0

        self._emitter = event_emitter if event_emitter is not None else EventEmitter()

    @property
    def score(self) -> int:
        return self._score.score

    @property
    def level(self) -> int:
        return self._level

    @property
    def speed_multiplier(self) -> float:
        return self._speed_multiplier

    @property
    def food_count(self) -> int:
        return self._food_count

    @property
    def elapsed_seconds(self) -> float:
        return self._elapsed_seconds

    def on_food_eaten(self) -> None:
        """Called when the snake eats a food pellet."""
        # Score increase: base + level bonus
        points = self._base_score_per_food + (self._level - 1) * self._level_bonus_per_level
        if not self._score.add_score(points):
            # Invalid addition (shouldn't happen with positive points) - ignore
            return

        self._food_count += 1
        old_level = self._level
        old_speed = self._speed_multiplier
        reason = ""

        # Check level up
        if self._food_count % self._foods_per_level == 0:
            self._level += 1
            reason = "food"

        # Check speed increase (every 5 foods, independent of level)
        if self._food_count % 5 == 0:
            self._increase_speed()
            if not reason:
                reason = "food"

        if old_level != self._level or old_speed != self._speed_multiplier:
            self._emit_difficulty_change(old_level, old_speed, reason or "food")

    def on_time_tick(self, seconds: float) -> None:
        """Called periodically with elapsed seconds since last tick."""
        if not isinstance(seconds, (int, float)) or seconds <= 0:
            return

        self._elapsed_seconds += seconds
        old_level = self._level
        old_speed = self._speed_multiplier
        reason = ""

        # Speed increase based on time interval
        if self._elapsed_seconds - self._last_speed_increase_time >= self._speed_increase_interval_seconds:
            self._increase_speed()
            self._last_speed_increase_time = self._elapsed_seconds
            reason = "time"

        if old_level != self._level or old_speed != self._speed_multiplier:
            self._emit_difficulty_change(old_level, old_speed, reason or "time")

    def reset(self) -> None:
        """Reset all state to initial values."""
        old_level = self._level
        old_speed = self._speed_multiplier
        self._score.reset()
        self._level = 1
        self._food_count = 0
        self._speed_multiplier = 1.0
        self._elapsed_seconds = 0.0
        self._last_speed_increase_time = 0.0
        if old_level != 1 or old_speed != 1.0:
            self._emit_difficulty_change(old_level, 1, old_speed, 1.0, "reset")

    def subscribe(self, event_name: str, callback) -> None:
        """Subscribe to an event (e.g., 'difficulty_change')."""
        self._emitter.subscribe(event_name, callback)

    def unsubscribe(self, event_name: str, callback) -> None:
        """Unsubscribe from an event."""
        self._emitter.unsubscribe(event_name, callback)

    def _increase_speed(self) -> None:
        """Increase speed multiplier, capped at max."""
        new_speed = self._speed_multiplier + self._speed_increment
        self._speed_multiplier = min(new_speed, self._max_speed_multiplier)

    def _emit_difficulty_change(
        self,
        old_level: int,
        new_level: int,
        old_speed: float,
        new_speed: float,
        reason: str,
    ) -> None:
        event = DifficultyChangeEvent(
            old_level=old_level,
            new_level=new_level,
            old_speed_multiplier=old_speed,
            new_speed_multiplier=new_speed,
            reason=reason,
        )
        self._emitter.emit("difficulty_change", event)