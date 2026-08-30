from dataclasses import dataclass
from datetime import datetime

@dataclass
class Player:
    id: int
    username: str
    email: str
    password_hash: str
    created_at: datetime
    updated_at: datetime

@dataclass
class Session:
    token: str
    player_id: int
    created_at: datetime
    expires_at: datetime

@dataclass
class InventoryItem:
    id: int
    player_id: int
    item_type: str
    quantity: int
    metadata: str  # JSON string

@dataclass
class WorldState:
    key: str
    value: str
    updated_at: datetime