from dataclasses import dataclass
from typing import List

@dataclass
class CombatSimulationResult:
    """Result of a single combat simulation."""
    player_damage: float
    enemy_damage: float
    outcome: str  # "win", "loss", or "draw"

@dataclass
class TTKOutlierDetection:
    """Time To Kill (TTK) outlier detection result."""
    average_ttk: float
    outliers: List[float]  # List of TTK values considered outliers