"""Interest management: determine which players should receive updates."""
from typing import Dict, List, Set
from .room_manager import Player, Room, Zone


def get_visible_players(room: Room, player: Player, view_radius: float) -> List[Player]:
    """Return all players within view_radius of the given player."""
    visible: Set[str] = set()
    # Check the player's own zone and neighboring zones
    if not player.zone:
        return []
    # Simple approach: check all zones that overlap the view circle
    # For simplicity, we'll just check all players in the room (could be optimized)
    for other in room.players.values():
        if other.id == player.id:
            continue
        dx = other.x - player.x
        dy = other.y - player.y
        if dx*dx + dy*dy <= view_radius*view_radius:
            visible.add(other.id)
    return [room.players[pid] for pid in visible]


def build_state_update(room: Room, player: Player, view_radius: float) -> dict:
    """Build a state update message for a player."""
    visible = get_visible_players(room, player, view_radius)
    return {
        "type": "state",
        "players": [p.to_dict() for p in visible],
        "you": player.to_dict()
    }