"""
World state management for the MMO server.
Handles players, zones, interest management, and reconnection slots.
"""
import asyncio
import json
import math
import time
from typing import Dict, List, Optional, Set, Tuple

# Zone size for spatial partitioning
ZONE_SIZE = 100.0

class Player:
    """Represents a connected player."""
    def __init__(self, player_id: str, token: str, name: str):
        self.id = player_id
        self.token = token
        self.name = name
        self.x = 0.0
        self.y = 0.0
        self.zone: Optional[Tuple[int, int]] = None
        self.connected = False
        self.socket = None
        self.last_seen = time.time()
        self.rate_limit_count = 0
        self.rate_limit_reset = time.time()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "x": self.x,
            "y": self.y,
            "zone": self.zone
        }

class World:
    """Manages all players and spatial zones."""
    def __init__(self):
        self.players: Dict[str, Player] = {}
        self.zones: Dict[Tuple[int, int], Set[str]] = {}
        self.reconnection_slots: Dict[str, float] = {}  # player_id -> expiry timestamp

    def _get_zone(self, x: float, y: float) -> Tuple[int, int]:
        return (int(x // ZONE_SIZE), int(y // ZONE_SIZE))

    def add_player(self, player: Player) -> None:
        """Add a new player to the world."""
        self.players[player.id] = player
        self._update_zone(player)

    def remove_player(self, player_id: str) -> None:
        """Remove a player from the world."""
        player = self.players.get(player_id)
        if player:
            self._remove_from_zone(player)
            del self.players[player_id]

    def _update_zone(self, player: Player) -> None:
        """Update player's zone membership."""
        new_zone = self._get_zone(player.x, player.y)
        if player.zone != new_zone:
            if player.zone:
                self._remove_from_zone(player)
            player.zone = new_zone
            self.zones.setdefault(new_zone, set()).add(player.id)

    def _remove_from_zone(self, player: Player) -> None:
        if player.zone:
            zone_players = self.zones.get(player.zone)
            if zone_players:
                zone_players.discard(player.id)
                if not zone_players:
                    del self.zones[player.zone]
            player.zone = None

    def get_nearby_players(self, player: Player, radius: float = 150.0) -> List[Player]:
        """Return players within a radius using zone adjacency."""
        if not player.zone:
            return []
        cx, cy = player.zone
        nearby_ids: Set[str] = set()
        # Check 3x3 grid around player's zone
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                zone = (cx + dx, cy + dy)
                ids = self.zones.get(zone, set())
                nearby_ids.update(ids)
        # Filter by actual distance
        result = []
        for pid in nearby_ids:
            if pid == player.id:
                continue
            other = self.players.get(pid)
            if other and other.connected:
                dist = math.hypot(player.x - other.x, player.y - other.y)
                if dist <= radius:
                    result.append(other)
        return result

    def update(self, dt: float) -> None:
        """Update world state (placeholder for future physics/AI)."""
        # In a real implementation, this would move NPCs, process events, etc.
        pass

    def broadcast_state(self) -> None:
        """Send state updates to all connected players."""
        for player in self.players.values():
            if not player.connected or not player.socket:
                continue
            nearby = self.get_nearby_players(player)
            state = {
                "type": "state",
                "players": [p.to_dict() for p in nearby],
                "you": player.to_dict()
            }
            try:
                asyncio.create_task(player.socket.send(json.dumps(state)))
            except Exception:
                # Socket may be closed; will be handled by disconnect
                pass

    # Reconnection slot management
    def hold_reconnection_slot(self, player_id: str, hold_seconds: float = 30.0) -> None:
        """Reserve a slot for a disconnected player."""
        self.reconnection_slots[player_id] = time.time() + hold_seconds

    def release_reconnection_slot(self, player_id: str) -> None:
        """Remove a reconnection slot."""
        self.reconnection_slots.pop(player_id, None)

    def can_reconnect(self, player_id: str) -> bool:
        """Check if a player can reconnect (slot exists and not expired)."""
        expiry = self.reconnection_slots.get(player_id)
        if expiry is None:
            return False
        if time.time() > expiry:
            del self.reconnection_slots[player_id]
            return False
        return True

    def cleanup_expired_slots(self) -> None:
        """Remove expired reconnection slots."""
        now = time.time()
        expired = [pid for pid, exp in self.reconnection_slots.items() if now > exp]
        for pid in expired:
            del self.reconnection_slots[pid]

# ----------------------------------------------------------------------
# Unit tests (run with `python world.py`)
# ----------------------------------------------------------------------
if __name__ == "__main__":
    import unittest

    class TestWorld(unittest.TestCase):
        def setUp(self):
            self.world = World()
            self.p1 = Player("p1", "token1", "Alice")
            self.p2 = Player("p2", "token2", "Bob")
            self.p3 = Player("p3", "token3", "Charlie")

        def test_add_player_and_zone(self):
            self.world.add_player(self.p1)
            self.assertIn("p1", self.world.players)
            self.assertEqual(self.p1.zone, (0, 0))

        def test_zone_update(self):
            self.world.add_player(self.p1)
            self.p1.x = 150.0
            self.world._update_zone(self.p1)
            self.assertEqual(self.p1.zone, (1, 0))

        def test_nearby_players(self):
            self.world.add_player(self.p1)
            self.world.add_player(self.p2)
            self.p1.connected = True
            self.p2.connected = True
            self.p2.x = 10.0
            self.p2.y = 10.0
            nearby = self.world.get_nearby_players(self.p1)
            self.assertIn(self.p2, nearby)

        def test_reconnection_slot(self):
            self.world.hold_reconnection_slot("p1", hold_seconds=30)
            self.assertTrue(self.world.can_reconnect("p1"))
            self.world.release_reconnection_slot("p1")
            self.assertFalse(self.world.can_reconnect("p1"))

    unittest.main()