import logging
from typing import Set, Dict, Any

logger = logging.getLogger(__name__)

class Zone:
    """A spatial region containing players. Interest management is per-zone."""
    def __init__(self, zone_id: str):
        self.zone_id = zone_id
        self.players: Set[str] = set()  # set of player_ids

    def add_player(self, player_id: str) -> None:
        self.players.add(player_id)

    def remove_player(self, player_id: str) -> None:
        self.players.discard(player_id)

    def get_player_ids(self) -> Set[str]:
        return self.players.copy()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "zone_id": self.zone_id,
            "players": list(self.players),
        }