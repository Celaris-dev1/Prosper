import asyncio
import json
import logging
import time
from collections import defaultdict
from typing import Dict, Set, Optional

logger = logging.getLogger(__name__)

class PlayerSession:
    """Represents a connected player."""
    def __init__(self, player_id: str, websocket):
        self.player_id = player_id
        self.websocket = websocket
        self.position = [0.0, 0.0, 0.0]  # x,y,z
        self.health = 100
        self.room_id = None
        self.last_active = time.time()

    async def send(self, data: dict):
        """Send a JSON message to this player."""
        try:
            await self.websocket.send(json.dumps(data))
        except Exception as e:
            logger.error(f"Failed to send to {self.player_id}: {e}")

class Room:
    """A game zone with players and interest management."""
    def __init__(self, room_id: str, tick_rate: float):
        self.room_id = room_id
        self.players: Dict[str, PlayerSession] = {}
        self.tick_rate = tick_rate
        self.view_distance = 50.0  # interest radius

    def add_player(self, player: PlayerSession):
        self.players[player.player_id] = player
        player.room_id = self.room_id

    def remove_player(self, player_id: str):
        if player_id in self.players:
            del self.players[player_id]

    def get_visible_players(self, observer: PlayerSession) -> Set[str]:
        """Return IDs of players within view distance of observer."""
        visible = set()
        for pid, other in self.players.items():
            if pid == observer.player_id:
                continue
            if self._distance(observer.position, other.position) <= self.view_distance:
                visible.add(pid)
        return visible

    def _distance(self, a: list, b: list) -> float:
        return sum((x-y)**2 for x, y in zip(a, b)) ** 0.5

    async def broadcast_state(self):
        """Send state updates to players based on interest."""
        for player in self.players.values():
            visible_ids = self.get_visible_players(player)
            state = {
                "type": "state",
                "players": {
                    pid: {
                        "position": self.players[pid].position,
                        "health": self.players[pid].health
                    } for pid in visible_ids
                },
                "self": {
                    "position": player.position,
                    "health": player.health
                }
            }
            await player.send(state)

class RoomManager:
    """Manages rooms, player connections, and the tick loop."""
    def __init__(self, config: dict):
        self.config = config
        self.rooms: Dict[str, Room] = {}
        self.players: Dict[str, PlayerSession] = {}
        self.pending_reconnect: Dict[str, float] = {}  # player_id -> disconnect_time
        self.reconnect_slot = config.get("reconnect_slot_seconds", 30)
        self.tick_rate = config.get("tick_rate", 20)
        self.tick_task = None
        self._lock = asyncio.Lock()

    async def connect_player(self, player_id: str, websocket) -> None:
        """Register a player, possibly reconnecting an existing slot."""
        async with self._lock:
            # If player was disconnected recently, reuse slot
            if player_id in self.pending_reconnect:
                del self.pending_reconnect[player_id]
                logger.info(f"Reconnecting player {player_id} within slot")
                # Remove old session if any
                if player_id in self.players:
                    old = self.players[player_id]
                    await old.websocket.close(code=4000, reason="Replaced")
                    del self.players[player_id]

            player = PlayerSession(player_id, websocket)
            self.players[player_id] = player

            # Assign to a room (simple: single room for now)
            room_id = "main"
            if room_id not in self.rooms:
                self.rooms[room_id] = Room(room_id, self.tick_rate)
            self.rooms[room_id].add_player(player)

            # Ensure tick loop is running
            if self.tick_task is None or self.tick_task.done():
                self.tick_task = asyncio.create_task(self._tick_loop())

    async def disconnect_player(self, player_id: str) -> None:
        """Handle player disconnect, keep slot for reconnect."""
        async with self._lock:
            player = self.players.get(player_id)
            if not player:
                return
            room = self.rooms.get(player.room_id)
            if room:
                room.remove_player(player_id)
            del self.players[player_id]
            self.pending_reconnect[player_id] = time.time()
            logger.info(f"Player {player_id} disconnected, slot held")

    async def process_message(self, player_id: str, msg: dict) -> None:
        """Process a game message from a player."""
        player = self.players.get(player_id)
        if not player:
            return
        msg_type = msg.get("type")
        if msg_type == "move":
            # Validate position
            pos = msg.get("position")
            if isinstance(pos, list) and len(pos) == 3:
                player.position = [float(x) for x in pos]
        elif msg_type == "shoot":
            # Handle shoot event (placeholder)
            pass
        # Other message types can be added

    async def _tick_loop(self):
        """Run at 20Hz to broadcast state."""
        interval = 1.0 / self.tick_rate
        while True:
            start = time.time()
            async with self._lock:
                for room in self.rooms.values():
                    await room.broadcast_state()
                # Clean up stale reconnect slots
                now = time.time()
                expired = [pid for pid, t in self.pending_reconnect.items()
                           if now - t > self.reconnect_slot]
                for pid in expired:
                    del self.pending_reconnect[pid]
                    logger.info(f"Reconnect slot expired for {pid}")
            elapsed = time.time() - start
            sleep_time = max(0, interval - elapsed)
            await asyncio.sleep(sleep_time)