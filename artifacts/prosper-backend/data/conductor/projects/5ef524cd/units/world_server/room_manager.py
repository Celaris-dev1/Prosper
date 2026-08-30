"""
Room/Zone manager for interest management.
Each room handles a spatial region; players only receive updates from their current room.
"""
import asyncio
import json
from typing import Dict, List, Set

from player import Player

class Room:
    def __init__(self, zone_id: str):
        self.zone_id = zone_id
        self.players: Set[str] = set()  # player IDs

    def add(self, player_id: str):
        self.players.add(player_id)

    def remove(self, player_id: str):
        self.players.discard(player_id)

    def broadcast(self, message: dict, exclude: str = None):
        """Send a message to all players in the room."""
        for pid in self.players:
            if pid == exclude:
                continue
            player = Player.get(pid)
            if player and player.connected:
                asyncio.create_task(player.send(message))

class RoomManager:
    def __init__(self):
        self.rooms: Dict[str, Room] = {}

    def get_room(self, zone_id: str) -> Room:
        if zone_id not in self.rooms:
            self.rooms[zone_id] = Room(zone_id)
        return self.rooms[zone_id]

    def add_player(self, player: Player):
        room = self.get_room(player.zone_id)
        room.add(player.id)
        # Notify others
        room.broadcast({
            "type": "player_joined",
            "player_id": player.id,
            "x": player.x,
            "y": player.y
        }, exclude=player.id)

    def remove_player(self, player: Player):
        room = self.get_room(player.zone_id)
        room.remove(player.id)
        room.broadcast({
            "type": "player_left",
            "player_id": player.id
        }, exclude=player.id)

    def broadcast_state(self, player: Player):
        """Send player's new position to all in room."""
        room = self.get_room(player.zone_id)
        message = {
            "type": "state",
            "player_id": player.id,
            "x": player.x,
            "y": player.y,
            "vx": player.vx,
            "vy": player.vy
        }
        room.broadcast(message, exclude=player.id)

    def broadcast_chat(self, player: Player, text: str):
        room = self.get_room(player.zone_id)
        room.broadcast({
            "type": "chat",
            "player_id": player.id,
            "text": text
        })

    def tick(self):
        """Placeholder for per-tick logic (e.g., physics updates)."""
        # Could iterate players and update positions based on velocity
        pass

    def move_player(self, player: Player, new_zone: str):
        """Handle zone change."""
        if player.zone_id == new_zone:
            return
        old_room = self.get_room(player.zone_id)
        old_room.remove(player.id)
        old_room.broadcast({"type": "player_left", "player_id": player.id}, exclude=player.id)

        player.zone_id = new_zone
        new_room = self.get_room(new_zone)
        new_room.add(player.id)
        new_room.broadcast({
            "type": "player_joined",
            "player_id": player.id,
            "x": player.x,
            "y": player.y
        }, exclude=player.id)