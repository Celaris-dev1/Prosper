from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Obstacle:
    """Represents an obstacle in a level."""
    id: str
    name: str
    difficulty: int = 1


@dataclass
class Level:
    """Represents a single level in the progression."""
    id: str
    name: str
    order: int
    obstacles: List[Obstacle] = field(default_factory=list)
    required_score: int = 0
    is_locked: bool = True


@dataclass
class LevelConfig:
    """Configuration for the level progression system."""
    levels: List[Level] = field(default_factory=list)
    start_level_id: Optional[str] = None


@dataclass
class LevelProgressionResult:
    """Result of a progression attempt."""
    success: bool
    current_level: Optional[Level] = None
    next_level: Optional[Level] = None
    message: str = ""