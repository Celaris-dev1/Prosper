from typing import Dict, List, Optional

from .models import LevelConfig, LevelState, Obstacle, PowerUpConfig, PowerUpType


class LevelProgressionService:
    """Manages level progression, speed scaling, and power-up effects."""

    # Base configurations for levels 1-5; higher levels are generated procedurally.
    _BASE_LEVELS: Dict[int, LevelConfig] = {
        1: LevelConfig(
            level_number=1,
            speed=5.0,
            obstacles=[],
            power_ups=[
                PowerUpConfig(type=PowerUpType.SLOW_GROWTH, x=10, y=10, duration=5.0),
                PowerUpConfig(type=PowerUpType.SHIELD, x=20, y=20, duration=3.0),
            ],
            score_to_advance=100,
            time_limit=60.0,
        ),
        2: LevelConfig(
            level_number=2,
            speed=6.5,
            obstacles=[Obstacle(x=15, y=15, width=2, height=2)],
            power_ups=[
                PowerUpConfig(type=PowerUpType.SHIELD, x=30, y=30, duration=4.0),
            ],
            score_to_advance=200,
            time_limit=60.0,
        ),
        3: LevelConfig(
            level_number=3,
            speed=8.0,
            obstacles=[
                Obstacle(x=5, y=5, width=1, height=3),
                Obstacle(x=25, y=25, width=3, height=1),
            ],
            power_ups=[
                PowerUpConfig(type=PowerUpType.SLOW_GROWTH, x=15, y=15, duration=6.0),
                PowerUpConfig(type=PowerUpType.SPEED_BOOST, x=35, y=35, duration=2.0),
            ],
            score_to_advance=300,
            time_limit=60.0,
        ),
        4: LevelConfig(
            level_number=4,
            speed=9.5,
            obstacles=[
                Obstacle(x=10, y=10, width=2, height=2),
                Obstacle(x=20, y=20, width=2, height=2),
                Obstacle(x=30, y=30, width=2, height=2),
            ],
            power_ups=[
                PowerUpConfig(type=PowerUpType.SHIELD, x=40, y=40, duration=5.0),
            ],
            score_to_advance=400,
            time_limit=60.0,
        ),
        5: LevelConfig(
            level_number=5,
            speed=11.0,
            obstacles=[
                Obstacle(x=5, y=5, width=1, height=5),
                Obstacle(x=15, y=15, width=5, height=1),
                Obstacle(x=25, y=25, width=2, height=2),
            ],
            power_ups=[
                PowerUpConfig(type=PowerUpType.SLOW_GROWTH, x=10, y=10, duration=7.0),
                PowerUpConfig(type=PowerUpType.SHIELD, x=30, y=30, duration=6.0),
                PowerUpConfig(type=PowerUpType.SPEED_BOOST, x=45, y=45, duration=3.0),
            ],
            score_to_advance=500,
            time_limit=60.0,
        ),
    }

    def __init__(self, initial_level: int = 1):
        if initial_level < 1:
            raise ValueError("initial_level must be >= 1")
        self._state = LevelState(current_level=initial_level)

    def get_level_config(self, level_number: int) -> LevelConfig:
        """Return the configuration for a given level, generating if needed."""
        if level_number < 1:
            raise ValueError("level_number must be >= 1")
        if level_number in self._BASE_LEVELS:
            return self._BASE_LEVELS[level_number]
        return self._generate_level(level_number)

    def get_current_state(self) -> LevelState:
        """Return a copy of the current state."""
        return LevelState(**self._state.__dict__)

    def advance_level(self) -> LevelState:
        """Advance to the next level and reset temporary effects."""
        self._state.current_level += 1
        self._state.shield_active = False
        self._state.shield_remaining = 0.0
        self._state.slow_growth_active = False
        self._state.slow_growth_remaining = 0.0
        return self.get_current_state()

    def update_score(self, points: int) -> LevelState:
        """Add points to the current score."""
        if points < 0:
            raise ValueError("points must be non-negative")
        self._state.score += points
        return self.get_current_state()

    def apply_power_up(self, power_up_type: PowerUpType, duration: float) -> LevelState:
        """Apply a power-up effect to the current state."""
        if duration <= 0:
            raise ValueError("duration must be positive")
        if power_up_type == PowerUpType.SHIELD:
            self._state.shield_active = True
            self._state.shield_remaining = duration
        elif power_up_type == PowerUpType.SLOW_GROWTH:
            self._state.slow_growth_active = True
            self._state.slow_growth_remaining = duration
        elif power_up_type == PowerUpType.SPEED_BOOST:
            # Speed boost is handled by the game engine; we just record it.
            # For now, we don't store it in state, but we could add a field.
            pass
        else:
            raise ValueError(f"Unsupported power-up type: {power_up_type}")
        return self.get_current_state()

    def _generate_level(self, level_number: int) -> LevelConfig:
        """Generate a procedural level for high numbers."""
        speed = 5.0 + (level_number - 1) * 1.5
        # Simple deterministic obstacle generation
        obstacles = [
            Obstacle(x=(i * 7) % 50, y=(i * 11) % 50, width=2, height=2)
            for i in range(level_number % 5 + 1)
        ]
        power_ups = [
            PowerUpConfig(
                type=PowerUpType.SHIELD,
                x=(level_number * 3) % 50,
                y=(level_number * 5) % 50,
                duration=3.0 + (level_number % 3),
            )
        ]
        return LevelConfig(
            level_number=level_number,
            speed=speed,
            obstacles=obstacles,
            power_ups=power_ups,
            score_to_advance=100 * level_number,
            time_limit=60.0,
        )