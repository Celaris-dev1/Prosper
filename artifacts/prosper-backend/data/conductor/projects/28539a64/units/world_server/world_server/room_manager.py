"""Room/zone management and interest management via spatial grid."""
import math
from typing import Dict, List, Set, Optional, Tuple
from .game_state import Entity, GameState


class Zone:
    """A zone (room) with a spatial hash grid for interest management."""
    def __init__(self, zone_id: str, width: float = 1000.0, height: float = 1000.0, cell_size: float = 100.0):
        self.zone_id = zone_id
        self.width = width
        self.height = height
        self.cell_size = cell_size
        self.grid: Dict[Tuple[int, int], Set[str]] = {}
        self.entity_zone: Dict[str, Tuple[int, int]] = {}

    def _cell_coords(self, x: float, y: float) -> Tuple[int, int]:
        return (int(x // self.cell_size), int(y // self.cell_size))

    def add_entity(self, entity: Entity):
        """Place entity into the grid."""
        cell = self._cell_coords(entity.x, entity.y)
        self.grid.setdefault(cell, set()).add(entity.id)
        self.entity_zone[entity.id] = cell
        entity.zone_id = self.zone_id

    def remove_entity(self, entity_id: str):
        """Remove entity from grid."""
        cell = self.entity_zone.pop(entity_id, None)
        if cell and cell in self.grid:
            self.grid[cell].discard(entity_id)
            if not self.grid[cell]:
                del self.grid[cell]

    def update_entity(self, entity: Entity):
        """Update entity position in grid if it changed cell."""
        new_cell = self._cell_coords(entity.x, entity.y)
        old_cell = self.entity_zone.get(entity.id)
        if old_cell != new_cell:
            self.remove_entity(entity.id)
            self.add_entity(entity)

    def get_nearby_entity_ids(self, x: float, y: float, radius: float) -> Set[str]:
        """Return entity IDs within radius using grid lookup."""
        min_cell_x = int((x - radius) // self.cell_size)
        max_cell_x = int((x + radius) // self.cell_size)
        min_cell_y = int((y - radius) // self.cell_size)
        max_cell_y = int((y + radius) // self.cell_size)
        nearby: Set[str] = set()
        for cx in range(min_cell_x, max_cell_x + 1):
            for cy in range(min_cell_y, max_cell_y + 1):
                cell = (cx, cy)
                if cell in self.grid:
                    nearby.update(self.grid[cell])
        # Filter by actual distance
        result = set()
        for eid in nearby:
            entity = self._get_entity(eid)
            if entity:
                dist = math.hypot(entity.x - x, entity.y - y)
                if dist <= radius:
                    result.add(eid)
        return result

    def _get_entity(self, entity_id: str) -> Optional[Entity]:
        # This is a placeholder; the actual entity lookup is done via GameState.
        # We'll store a reference to the game state in the manager.
        return self.game_state.get_entity(entity_id) if hasattr(self, 'game_state') else None


class RoomManager:
    """Manages zones and assigns entities to them."""
    def __init__(self, game_state: GameState):
        self.game_state = game_state
        self.zones: Dict[str, Zone] = {}
        self.entity_zone_map: Dict[str, str] = {}

    def create_zone(self, zone_id: str, width: float = 1000.0, height: float = 1000.0, cell_size: float = 100.0) -> Zone:
        zone = Zone(zone_id, width, height, cell_size)
        zone.game_state = self.game_state  # give zone access to game state
        self.zones[zone_id] = zone
        return zone

    def assign_entity_to_zone(self, entity: Entity, zone_id: str):
        """Place entity into a zone."""
        if entity.zone_id and entity.zone_id in self.zones:
            self.zones[entity.zone_id].remove_entity(entity.id)
        zone = self.zones.get(zone_id)
        if not zone:
            raise ValueError(f"Zone {zone_id} does not exist")
        zone.add_entity(entity)
        self.entity_zone_map[entity.id] = zone_id

    def remove_entity(self, entity_id: str):
        """Remove entity from its zone."""
        zone_id = self.entity_zone_map.pop(entity_id, None)
        if zone_id and zone_id in self.zones:
            self.zones[zone_id].remove_entity(entity_id)

    def update_entity_position(self, entity: Entity):
        """Update entity position in its zone."""
        zone_id = self.entity_zone_map.get(entity.id)
        if zone_id and zone_id in self.zones:
            self.zones[zone_id].update_entity(entity)

    def get_nearby_entities(self, entity: Entity, radius: float) -> List[Entity]:
        """Get nearby entities for a given entity."""
        zone_id = self.entity_zone_map.get(entity.id)
        if not zone_id or zone_id not in self.zones:
            return []
        zone = self.zones[zone_id]
        nearby_ids = zone.get_nearby_entity_ids(entity.x, entity.y, radius)
        return [self.game_state.get_entity(eid) for eid in nearby_ids if eid != entity.id]