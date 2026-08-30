"""Data models for the persistence layer."""
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


@dataclass
class Player:
    """Represents a player account."""
    id: Optional[int] = None
    username: str = ""
    password_hash: str = ""
    faction: Optional[str] = None
    gold: int = 0
    x: float = 0.0
    y: float = 0.0
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class World:
    """Represents a game world instance."""
    id: Optional[int] = None
    name: str = ""
    max_players: int = 100
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ChatMessage:
    """Represents a chat message in a world."""
    id: Optional[int] = None
    world_id: int = 0
    player_id: int = 0
    message: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)