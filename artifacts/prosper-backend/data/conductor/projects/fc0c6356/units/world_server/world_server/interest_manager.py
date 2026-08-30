"""Interest management for spatial awareness."""
from typing import Dict, Set, Optional
from dataclasses import dataclass, field


@dataclass
class InterestArea:
    """Represents a player's area of interest."""
    player_id: str
    room_id: str
    position: tuple = (0, 0, 0)  # (x, y, z)
    view_distance: float = 100.0
    interested_entities: Set[str] = field(default_factory=set)


class InterestManager:
    """Tracks which entities each player is interested in."""

    def __init__(self):
        self._interests: Dict[str, InterestArea] = {}  # player_id -> InterestArea

    def register_player(self, player_id: str, room_id: str, position: tuple = (0, 0, 0), view_distance: float = 100.0):
        """Register a player's interest area."""
        self._interests[player_id] = InterestArea(
            player_id=player_id,
            room_id=room_id,
            position=position,
            view_distance=view_distance
        )

    def unregister_player(self, player_id: str):
        """Remove a player's interest area."""
        self._interests.pop(player_id, None)

    def update_position(self, player_id: str, position: tuple):
        """Update a player's position."""
        if player_id in self._interests:
            self._interests[player_id].position = position

    def update_view_distance(self, player_id: str, distance: float):
        """Update a player's view distance."""
        if player_id in self._interests:
            self._interests[player_id].view_distance = distance

    def get_interested_entities(self, player_id: str, all_entities: Dict[str, Dict]) -> Set[str]:
        """Return set of entity IDs the player should receive updates for."""
        interest = self._interests.get(player_id)
        if not interest:
            return set()
        # Simple distance-based filtering
        interested = set()
        for entity_id, entity in all_entities.items():
            if entity.get("room_id") != interest.room_id:
                continue
            # Compute distance (simplified, ignoring Y for now)
            pos = entity.get("position", (0, 0, 0))
            dx = pos[0] - interest.position[0]
            dz = pos[2] - interest.position[2]
            dist_sq = dx*dx + dz*dz
            if dist_sq <= interest.view_distance ** 2:
                interested.add(entity_id)
        return interested

    def get_players_in_room(self, room_id: str) -> Set[str]:
        """Return all player_ids registered in a room."""
        return {pid for pid, ia in self._interests.items() if ia.room_id == room_id}