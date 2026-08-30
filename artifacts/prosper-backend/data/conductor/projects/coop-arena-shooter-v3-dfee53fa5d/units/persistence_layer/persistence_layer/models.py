from dataclasses import dataclass
from typing import Optional

@dataclass
class Player:
    id: int
    name: str
    inventory_id: int

@dataclass
class Session:
    id: int
    player_id: int
    start_time: int
    end_time: Optional[int]

@dataclass
class InventoryItem:
    id: int
    player_id: int
    item_type: str

@dataclass
class WorldState:
    id: int
    state_data: Dict[str, str]