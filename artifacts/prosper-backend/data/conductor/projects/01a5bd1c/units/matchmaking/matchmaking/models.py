from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional
from uuid import uuid4


class Faction(str, Enum):
    ALLIANCE = "alliance"
    HORDE = "horde"
    NEUTRAL = "neutral"


class MatchStatus(str, Enum):
    PENDING = "pending"
    MATCHED = "matched"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass
class Player:
    player_id: str
    name: str
    faction: Faction
    level: int
    region: str = "us-east"

    def __post_init__(self) -> None:
        if not self.player_id or not self.name:
            raise ValueError("player_id and name are required")
        if self.level < 1 or self.level > 100:
            raise ValueError("level must be between 1 and 100")
        if not isinstance(self.faction, Faction):
            try:
                self.faction = Faction(self.faction)
            except ValueError:
                raise ValueError(f"invalid faction: {self.faction}")


@dataclass
class MatchRequest:
    player: Player
    criteria: Dict[str, object] = field(default_factory=dict)
    request_id: str = field(default_factory=lambda: str(uuid4()))
    status: MatchStatus = MatchStatus.PENDING
    world_id: Optional[str] = None
    created_at: float = field(default_factory=lambda: __import__("time").time())

    def __post_init__(self) -> None:
        if not isinstance(self.player, Player):
            raise TypeError("player must be a Player instance")
        if not isinstance(self.criteria, dict):
            raise TypeError("criteria must be a dict")


@dataclass
class MatchResult:
    request_id: str
    status: MatchStatus
    world_id: Optional[str] = None
    message: str = ""


@dataclass
class World:
    world_id: str
    name: str
    region: str
    max_players: int = 100
    current_players: int = 0
    faction: Optional[Faction] = None  # None = mixed

    def can_accept(self, player: Player) -> bool:
        if self.current_players >= self.max_players:
            return False
        if self.faction is not None and self.faction != player.faction:
            return False
        return True