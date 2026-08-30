"""Core game state entities and update logic."""
import time
import uuid
from typing import Dict, List, Optional, Any


class Entity:
    """Base entity in the game world."""
    def __init__(self, entity_id: str, x: float = 0.0, y: float = 0.0):
        self.id = entity_id
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.radius = 1.0
        self.zone_id: Optional[str] = None
        self.last_update = time.time()

    def update(self, dt: float):
        """Update position based on velocity."""
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.last_update = time.time()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize for network transmission."""
        return {
            "id": self.id,
            "x": round(self.x, 2),
            "y": round(self.y, 2),
            "vx": round(self.vx, 2),
            "vy": round(self.vy, 2),
            "radius": self.radius,
            "zone": self.zone_id,
        }


class Player(Entity):
    """Player entity with authentication and connection info."""
    def __init__(self, player_id: str, token: str, name: str, x: float = 0.0, y: float = 0.0):
        super().__init__(player_id, x, y)
        self.token = token
        self.name = name
        self.connected = False
        self.last_seen = time.time()
        self.input_queue: List[Dict[str, Any]] = []

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["name"] = self.name
        data["connected"] = self.connected
        return data


class GameState:
    """Holds all entities and provides update logic."""
    def __init__(self):
        self.entities: Dict[str, Entity] = {}
        self.players: Dict[str, Player] = {}

    def add_entity(self, entity: Entity):
        self.entities[entity.id] = entity
        if isinstance(entity, Player):
            self.players[entity.id] = entity

    def remove_entity(self, entity_id: str):
        if entity_id in self.entities:
            del self.entities[entity_id]
        if entity_id in self.players:
            del self.players[entity_id]

    def get_entity(self, entity_id: str) -> Optional[Entity]:
        return self.entities.get(entity_id)

    def get_player(self, player_id: str) -> Optional[Player]:
        return self.players.get(player_id)

    def update(self, dt: float):
        """Update all entities."""
        for entity in self.entities.values():
            entity.update(dt)

    def snapshot(self, entity_ids: List[str]) -> List[Dict[str, Any]]:
        """Return serialized state for a list of entity IDs."""
        result = []
        for eid in entity_ids:
            entity = self.entities.get(eid)
            if entity:
                result.append(entity.to_dict())
        return result