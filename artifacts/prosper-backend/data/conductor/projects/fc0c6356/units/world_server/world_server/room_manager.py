"""Room and zone management for the world server."""
import asyncio
import time
import uuid
from typing import Dict, Optional, Set
from dataclasses import dataclass, field


@dataclass
class Player:
    """Represents a connected player."""
    player_id: str
    token: str
    connection_id: str
    room_id: Optional[str] = None
    last_seen: float = field(default_factory=time.time)
    disconnected: bool = False


@dataclass
class Room:
    """A game room (sky island zone)."""
    room_id: str
    max_players: int = 20
    players: Dict[str, Player] = field(default_factory=dict)  # player_id -> Player
    entities: Dict[str, Dict] = field(default_factory=dict)   # entity_id -> entity data


class RoomManager:
    """Manages rooms, player slots, and reconnection holds."""

    RECONNECT_HOLD_SECONDS = 30.0

    def __init__(self):
        self._rooms: Dict[str, Room] = {}
        self._player_room: Dict[str, str] = {}  # player_id -> room_id
        self._reconnect_slots: Dict[str, Player] = {}  # player_id -> Player (held)

    def create_room(self, room_id: Optional[str] = None, max_players: int = 20) -> Room:
        """Create a new room. If room_id is None, generate a UUID."""
        if room_id is None:
            room_id = str(uuid.uuid4())
        if room_id in self._rooms:
            raise ValueError(f"Room {room_id} already exists")
        room = Room(room_id=room_id, max_players=max_players)
        self._rooms[room_id] = room
        return room

    def get_room(self, room_id: str) -> Optional[Room]:
        return self._rooms.get(room_id)

    def join_room(self, player: Player, room_id: str) -> bool:
        """Add player to a room. Returns True if successful, False if room full or not found."""
        room = self._rooms.get(room_id)
        if not room:
            return False
        if len(room.players) >= room.max_players:
            return False
        # If player already in a room, leave it first
        if player.player_id in self._player_room:
            self.leave_room(player.player_id)
        room.players[player.player_id] = player
        player.room_id = room_id
        self._player_room[player.player_id] = room_id
        # Remove any reconnect hold
        self._reconnect_slots.pop(player.player_id, None)
        return True

    def leave_room(self, player_id: str) -> bool:
        """Remove player from their current room. Returns True if removed."""
        room_id = self._player_room.get(player_id)
        if not room_id:
            return False
        room = self._rooms.get(room_id)
        if room:
            room.players.pop(player_id, None)
        self._player_room.pop(player_id, None)
        return True

    def handle_disconnect(self, player: Player):
        """Mark player as disconnected and hold their slot for reconnection."""
        player.disconnected = True
        player.last_seen = time.time()
        # Keep the player in the room but mark disconnected
        # The slot is held for RECONNECT_HOLD_SECONDS
        self._reconnect_slots[player.player_id] = player

    def try_reconnect(self, player: Player) -> bool:
        """Attempt to reconnect a player to their held slot."""
        held = self._reconnect_slots.get(player.player_id)
        if not held:
            return False
        if time.time() - held.last_seen > self.RECONNECT_HOLD_SECONDS:
            # Slot expired
            self._reconnect_slots.pop(player.player_id, None)
            return False
        # Reassign connection
        room = self._rooms.get(held.room_id)
        if not room:
            return False
        # Replace old player object with new one
        room.players[player.player_id] = player
        player.room_id = held.room_id
        player.disconnected = False
        self._player_room[player.player_id] = held.room_id
        self._reconnect_slots.pop(player.player_id, None)
        return True

    def cleanup_expired_slots(self):
        """Remove reconnect slots that have expired."""
        now = time.time()
        expired = [pid for pid, p in self._reconnect_slots.items() if now - p.last_seen > self.RECONNECT_HOLD_SECONDS]
        for pid in expired:
            # Remove from room if still there
            self.leave_room(pid)
            self._reconnect_slots.pop(pid, None)

    def get_room_players(self, room_id: str) -> Set[str]:
        """Return set of player_ids in a room."""
        room = self._rooms.get(room_id)
        if not room:
            return set()
        return set(room.players.keys())

    def get_player_room(self, player_id: str) -> Optional[str]:
        return self._player_room.get(player_id)