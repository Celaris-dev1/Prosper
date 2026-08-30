from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import List, Optional, Dict, Any
from enum import Enum

class WeaponType(str, Enum):
    LASER = "laser"
    PLASMA = "plasma"
    KINETIC = "kinetic"
    MISSILE = "missile"

class WeaponConfig(BaseModel):
    id: str = Field(..., min_length=1, max_length=50)
    weapon_type: WeaponType
    damage: float = Field(..., gt=0)
    fire_rate: float = Field(..., gt=0)  # shots per second
    projectile_speed: float = Field(..., gt=0)  # m/s (used for hit chance)
    accuracy: float = Field(..., ge=0, le=1)  # base hit probability per shot
    range: float = Field(..., gt=0)  # effective range in meters
    critical_chance: float = Field(0.0, ge=0, le=1)
    critical_multiplier: float = Field(1.0, ge=1)

    @field_validator('critical_multiplier')
    @classmethod
    def critical_multiplier_must_be_ge_1(cls, v):
        if v < 1:
            raise ValueError('critical_multiplier must be >= 1')
        return v

class ShipConfig(BaseModel):
    id: str = Field(..., min_length=1, max_length=50)
    shield: float = Field(..., ge=0)
    hull: float = Field(..., gt=0)
    armor: float = Field(..., ge=0)  # reduces damage
    speed: float = Field(..., gt=0)  # m/s
    agility: float = Field(..., ge=0, le=1)  # affects dodge chance
    weapons: List[WeaponConfig] = Field(..., min_length=1)

class SimulationConfig(BaseModel):
    ship_a: ShipConfig
    ship_b: ShipConfig
    num_simulations: int = Field(100, ge=1, le=100000)
    max_time: float = Field(60.0, gt=0)  # seconds
    time_step: float = Field(0.1, gt=0, le=1.0)
    seed: Optional[int] = None

class SimulationResult(BaseModel):
    winner: str  # ship id
    time_to_kill: float  # seconds
    damage_dealt_a: float
    damage_dealt_b: float
    damage_taken_a: float
    damage_taken_b: float
    critical_hits_a: int
    critical_hits_b: int

class AnalysisConfig(BaseModel):
    ship_configs: List[ShipConfig] = Field(..., min_length=2)
    num_simulations_per_pair: int = Field(100, ge=1, le=10000)
    max_time: float = Field(60.0, gt=0)
    time_step: float = Field(0.1, gt=0, le=1.0)
    seed: Optional[int] = None
    dominance_threshold: float = Field(0.6, ge=0.5, le=1.0)

class DominanceReport(BaseModel):
    dominant_ship_id: str
    win_rate: float
    average_ttk: float
    ttk_stddev: float
    sample_size: int

class TTKOutlier(BaseModel):
    ship_a_id: str
    ship_b_id: str
    ttk: float
    z_score: float
    result: SimulationResult

class PacingReport(BaseModel):
    ship_id: str
    ttk_progression: List[float]  # TTK for each upgrade tier
    pacing_score: float  # 0-1, 1 = perfect pacing

class AnalysisReport(BaseModel):
    dominance: List[DominanceReport]
    ttk_outliers: List[TTKOutlier]
    pacing: List[PacingReport]
    summary: Dict[str, Any]