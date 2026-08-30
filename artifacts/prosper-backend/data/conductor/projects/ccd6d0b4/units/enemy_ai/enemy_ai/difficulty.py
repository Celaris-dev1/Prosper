"""
Difficulty scaling for enemy stats.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass
class DifficultyConfig:
    """Configuration for a difficulty level."""
    level: int
    health_multiplier: float = 1.0
    damage_multiplier: float = 1.0
    speed_multiplier: float = 1.0
    aggro_radius_multiplier: float = 1.0
    attack_range_multiplier: float = 1.0


class DifficultyManager:
    """
    Manages difficulty scaling for enemy attributes.

    Attributes:
        _configs: Dictionary mapping level to DifficultyConfig.
        _current_level: Current difficulty level.
    """

    def __init__(self, base_configs: Dict[int, DifficultyConfig] = None) -> None:
        """
        Initialize with optional base configs.

        Args:
            base_configs: Mapping of level to config. If None, defaults are used.
        """
        self._configs = base_configs or self._default_configs()
        self._current_level = 1

    def _default_configs(self) -> Dict[int, DifficultyConfig]:
        """Create default configs for levels 1-5."""
        return {
            1: DifficultyConfig(level=1),
            2: DifficultyConfig(level=2, health_multiplier=1.2, damage_multiplier=1.1, speed_multiplier=1.05),
            3: DifficultyConfig(level=3, health_multiplier=1.5, damage_multiplier=1.25, speed_multiplier=1.1),
            4: DifficultyConfig(level=4, health_multiplier=1.8, damage_multiplier=1.4, speed_multiplier=1.15),
            5: DifficultyConfig(level=5, health_multiplier=2.2, damage_multiplier=1.6, speed_multiplier=1.2),
        }

    def set_level(self, level: int) -> None:
        """
        Set current difficulty level.

        Args:
            level: Difficulty level (>=1).
        """
        if level < 1:
            raise ValueError("level must be >= 1")
        self._current_level = level

    def get_scaled_stats(self, base_stats: Dict[str, float]) -> Dict[str, float]:
        """
        Apply difficulty multipliers to base stats.

        Args:
            base_stats: Dictionary with keys like 'health', 'damage', 'speed',
                        'aggro_radius', 'attack_range'.

        Returns:
            Scaled stats dictionary.
        """
        config = self._configs.get(self._current_level, self._configs[1])
        scaled = {}
        if 'health' in base_stats:
            scaled['health'] = base_stats['health'] * config.health_multiplier
        if 'damage' in base_stats:
            scaled['damage'] = base_stats['damage'] * config.damage_multiplier
        if 'speed' in base_stats:
            scaled['speed'] = base_stats['speed'] * config.speed_multiplier
        if 'aggro_radius' in base_stats:
            scaled['aggro_radius'] = base_stats['aggro_radius'] * config.aggro_radius_multiplier
        if 'attack_range' in base_stats:
            scaled['attack_range'] = base_stats['attack_range'] * config.attack_range_multiplier
        return scaled