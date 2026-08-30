"""Data models for the balance validator.

These dataclasses represent combatants, equipment, and simulation results.
All values are validated on construction to prevent invalid simulation inputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class DamageType(Enum):
    """Types of damage that can be dealt."""
    PHYSICAL = "physical"
    ENERGY = "energy"
    EXPLOSIVE = "explosive"


@dataclass(frozen=True)
class Weapon:
    """A weapon loadout for a combatant.

    Attributes:
        name: Display name.
        damage: Base damage per hit.
        fire_rate: Attacks per second.
        accuracy: Probability (0-1) that an attack lands.
        crit_chance: Probability (0-1) of a critical hit.
        crit_multiplier: Damage multiplier on a critical hit.
        damage_type: Type of damage dealt.
    """
    name: str
    damage: float
    fire_rate: float
    accuracy: float = 1.0
    crit_chance: float = 0.0
    crit_multiplier: float = 2.0
    damage_type: DamageType = DamageType.PHYSICAL

    def __post_init__(self) -> None:
        if self.damage < 0:
            raise ValueError("damage must be non-negative")
        if self.fire_rate <= 0:
            raise ValueError("fire_rate must be positive")
        if not 0.0 <= self.accuracy <= 1.0:
            raise ValueError("accuracy must be between 0 and 1")
        if not 0.0 <= self.crit_chance <= 1.0:
            raise ValueError("crit_chance must be between 0 and 1")
        if self.crit_multiplier < 1.0:
            raise ValueError("crit_multiplier must be >= 1.0")


@dataclass(frozen=True)
class Armor:
    """Armor that reduces incoming damage.

    Attributes:
        name: Display name.
        flat_reduction: Flat damage reduction per hit.
        percentage_reduction: Percentage (0-1) of damage reduced.
    """
    name: str
    flat_reduction: float = 0.0
    percentage_reduction: float = 0.0

    def __post_init__(self) -> None:
        if self.flat_reduction < 0:
            raise ValueError("flat_reduction must be non-negative")
        if not 0.0 <= self.percentage_reduction <= 1.0:
            raise ValueError("percentage_reduction must be between 0 and 1")


@dataclass
class Combatant:
    """A combatant in the simulation.

    Attributes:
        name: Identifier.
        health: Maximum health.
        base_attack: Base damage without weapon.
        base_defense: Flat damage reduction.
        speed: Affects attack cooldown (higher = faster).
        weapon: Optional weapon.
        armor: Optional armor.
    """
    name: str
    health: float
    base_attack: float = 10.0
    base_defense: float = 0.0
    speed: float = 1.0
    weapon: Optional[Weapon] = None
    armor: Optional[Armor] = None

    def __post_init__(self) -> None:
        if self.health <= 0:
            raise ValueError("health must be positive")
        if self.base_attack < 0:
            raise ValueError("base_attack must be non-negative")
        if self.base_defense < 0:
            raise ValueError("base_defense must be non-negative")
        if self.speed <= 0:
            raise ValueError("speed must be positive")


@dataclass(frozen=True)
class Loadout:
    """A complete combatant configuration for simulation."""
    combatant: Combatant
    weapon: Optional[Weapon] = None
    armor: Optional[Armor] = None

    def __post_init__(self) -> None:
        # Ensure weapon/armor are attached to the combatant for consistency
        object.__setattr__(self.combatant, "weapon", self.weapon)
        object.__setattr__(self.combatant, "armor", self.armor)


@dataclass(frozen=True)
class DuelOutcome:
    """Result of a single duel simulation."""
    winner: str
    loser: str
    ttk: float  # time to kill (seconds)
    damage_dealt_winner: float
    damage_taken_winner: float
    hits_winner: int
    hits_loser: int
    crits_winner: int
    crits_loser: int


@dataclass(frozen=True)
class SimulationResult:
    """Aggregated results from multiple Monte Carlo runs."""
    combatant_a: str
    combatant_b: str
    num_runs: int
    win_rate_a: float
    win_rate_b: float
    ttk_mean: float
    ttk_median: float
    ttk_std: float
    ttk_percentiles: Dict[int, float]  # e.g., {10: 1.2, 50: 2.3, 90: 4.5}
    outcomes: List[DuelOutcome] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a plain dictionary for serialization."""
        return {
            "combatant_a": self.combatant_a,
            "combatant_b": self.combatant_b,
            "num_runs": self.num_runs,
            "win_rate_a": self.win_rate_a,
            "win_rate_b": self.win_rate_b,
            "ttk_mean": self.ttk_mean,
            "ttk_median": self.ttk_median,
            "ttk_std": self.ttk_std,
            "ttk_percentiles": self.ttk_percentiles,
        }