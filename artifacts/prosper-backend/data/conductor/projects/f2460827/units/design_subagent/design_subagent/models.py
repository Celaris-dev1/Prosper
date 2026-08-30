from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
from enum import Enum

class DifficultyCurve(Enum):
    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    LOGARITHMIC = "logarithmic"
    STEP = "step"

class AssetType(Enum):
    SPRITE = "sprite"
    SOUND = "sound"
    MUSIC = "music"
    FONT = "font"
    SCENE = "scene"
    SCRIPT = "script"
    MATERIAL = "material"

class EnemyType(Enum):
    MELEE = "melee"
    RANGED = "ranged"
    SIEGE = "siege"
    BOSS = "boss"

@dataclass
class DesignGoals:
    target_playtime_minutes: int = 30
    difficulty_curve: DifficultyCurve = DifficultyCurve.LINEAR
    max_asset_count: int = 500
    max_memory_usage_mb: int = 512
    enemy_variety_target: int = 8
    min_fps: int = 60
    allowed_asset_types: List[AssetType] = None

    def __post_init__(self):
        if self.allowed_asset_types is None:
            self.allowed_asset_types = list(AssetType)

@dataclass
class BalanceConfig:
    player_health: int = 100
    player_damage: int = 20
    player_speed: float = 200.0
    enemy_healths: Dict[EnemyType, int] = None
    enemy_damages: Dict[EnemyType, int] = None
    enemy_speeds: Dict[EnemyType, float] = None
    enemy_spawn_rates: Dict[EnemyType, float] = None
    difficulty_scaling_factor: float = 1.0

    def __post_init__(self):
        if self.enemy_healths is None:
            self.enemy_healths = {
                EnemyType.MELEE: 50,
                EnemyType.RANGED: 30,
                EnemyType.SIEGE: 100,
                EnemyType.BOSS: 300,
            }
        if self.enemy_damages is None:
            self.enemy_damages = {
                EnemyType.MELEE: 10,
                EnemyType.RANGED: 15,
                EnemyType.SIEGE: 25,
                EnemyType.BOSS: 40,
            }
        if self.enemy_speeds is None:
            self.enemy_speeds = {
                EnemyType.MELEE: 150.0,
                EnemyType.RANGED: 120.0,
                EnemyType.SIEGE: 50.0,
                EnemyType.BOSS: 100.0,
            }
        if self.enemy_spawn_rates is None:
            self.enemy_spawn_rates = {
                EnemyType.MELEE: 0.8,
                EnemyType.RANGED: 0.5,
                EnemyType.SIEGE: 0.2,
                EnemyType.BOSS: 0.01,
            }

@dataclass
class AssetAuditResult:
    total_assets: int
    assets_by_type: Dict[AssetType, int]
    unused_assets: List[str]
    duplicate_assets: List[str]
    oversized_assets: List[Tuple[str, int]]  # (path, size_kb)
    is_compliant: bool
    violations: List[str]

@dataclass
class LevelDesign:
    width: int
    height: int
    rooms: List[Dict]
    enemy_placements: List[Tuple[int, int, EnemyType]]
    player_spawn: Tuple[int, int]
    gate_position: Tuple[int, int]
    difficulty_score: float
    estimated_playtime_seconds: float