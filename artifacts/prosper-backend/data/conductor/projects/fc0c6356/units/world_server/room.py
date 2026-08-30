import time
from typing import Dict, Optional, Tuple

class Player:
    def __init__(self, player_id: str, websocket):
        self.player_id = player_id
        self.websocket = websocket
        self.position = (0.0, 0.0, 0.0)
        self.room_id: Optional[str] = None
        self.disconnected = False
        self.last_seen = time.time()

class Room:
    def __init__(self, room_id: str, zone: Tuple[float, float, float, float] = None):
        self.room_id = room_id
        self.zone = zone  # (min_x, min_z, max_x, max_z) or None for infinite
        self.players: Dict[str, Player] = {}

    def add_player(self, player: Player):
        self.players[player.player_id] = player
        player.room_id = self.room_id

    def remove_player(self, player: Player):
        if player.player_id in self.players:
            del self.players[player.player_id]
            player.room_id = None

    def get_players_in_range(self, center: Tuple[float, float, float], radius: float) -> list:
        """Return players within radius of center (interest management)."""
        result = []
        for p in self.players.values():
            if p.disconnected:
                continue
            dx = p.position[0] - center[0]
            dy = p.position[1] - center[1]
            dz = p.position[2] - center[2]
            if dx*dx + dy*dy + dz*dz <= radius*radius:
                result.append(p)
        return result

class RoomManager:
    def __init__(self):
        self.rooms: Dict[str, Room] = {}
        self.players: Dict[str, Player] = {}
        self.default_room_id = "default"
        self._create_room(self.default_room_id)

    def _create_room(self, room_id: str, zone: Tuple[float, float, float, float] = None) -> Room:
        room = Room(room_id, zone)
        self.rooms[room_id] = room
        return room

    def join_room(self, player: Player, room_id: str) -> bool:
        if room_id not in self.rooms:
            return False
        # Leave current room if any
        if player.room_id:
            self.leave_room(player)
        room = self.rooms[room_id]
        room.add_player(player)
        self.players[player.player_id] = player
        return True

    def leave_room(self, player: Player):
        if player.room_id and player.room_id in self.rooms:
            room = self.rooms[player.room_id]
            room.remove_player(player)

    def get_player(self, player_id: str) -> Optional[Player]:
        return self.players.get(player_id)

    def remove_player(self, player_id: str):
        if player_id in self.players:
            del self.players[player_id]

    def get_room(self, room_id: str) -> Optional[Room]:
        return self.rooms.get(room_id)

    def update(self):
        """Called on each tick; can be extended for game logic."""
        pass