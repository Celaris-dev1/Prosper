from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class Strategy(Enum):
    """Player combat strategy modifiers."""
    AGGRESSIVE = "aggressive"
    DEFENSIVE = "defensive"
    BALANCED = "balanced"


@dataclass
class PlayerStats:
    """Player ship attributes."""
    damage: float = 10.0
    fire_rate: float = 2.0  # shots per second
    shield: float = 100.0
    speed: float = 5.0
    accuracy: float = 0.8  # probability of hit per shot


@dataclass
class EnemyStats:
    """Enemy ship attributes."""
    health: float = 50.0
    damage: float = 5.0
    speed: float = 2.0
    fire_rate: float = 1.0


@dataclass
class WaveConfig:
    """Configuration for a single enemy wave."""
    num_enemies: int = 10
    spawn_interval: float = 1.0  # seconds between spawns
    enemy_stats: EnemyStats = field(default_factory=EnemyStats)


@dataclass
class SimulationConfig:
    """Top-level configuration for a Monte Carlo simulation."""
    player_stats: PlayerStats = field(default_factory=PlayerStats)
    waves: List[WaveConfig] = field(default_factory=list)
    num_runs: int = 100
    strategy: Strategy = Strategy.BALANCED
    random_seed: Optional[int] = None


@dataclass
class CombatEvent:
    """A single event during a simulation run."""
    time: float
    event_type: str  # "spawn", "hit", "kill", "player_hit", "wave_start", "wave_end", "game_over"
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RunResult:
    """Results from a single simulation run."""
    run_id: int
    total_time: float
    kills: int
    player_damage_taken: float
    waves_completed: int
    events: List[CombatEvent] = field(default_factory=list)
    strategy: Strategy = Strategy.BALANCED


@dataclass
class SimulationResult:
    """Aggregated results from all runs."""
    config: SimulationConfig
    runs: List[RunResult] = field(default_factory=list)