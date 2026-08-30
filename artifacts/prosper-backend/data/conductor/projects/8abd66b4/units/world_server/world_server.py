"""
World Server - Cooperative Arena Shooter v3
Node.js WebSocket server implemented in Python (asyncio + websockets).

Features:
- Room/zone management with interest-based updates
- 20 Hz tick loop for state broadcast
- Reconnection with 30-second slot hold
- JWT authentication (consumes auth_server)
- Persistence via persistence_layer (SQLite)
- Rate limiting per connection

Dependencies:
- websockets
- python-dotenv (for env vars)
- Auth server (assumed to provide verify_token)
- Persistence layer (assumed to provide session handling)
"""

import asyncio
import json
import logging
import os
import time
from typing import Dict, Set, Optional, Any

import websockets
from websockets.server import WebSocketServerProtocol

# Assume auth_server and persistence_layer are installed/available
# They would be imported from their respective modules:
# from auth_server import verify_token, blacklist_token
# from persistence_layer import get_player_by_id, save_session, delete_session

# For demonstration, we define stubs that mimic expected interfaces.
# In production, replace with actual imports.
def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """Validate JWT and return payload (contains player_id)."""
    # Placeholder - actual implementation would call auth_server
    if token.startswith("valid_"):
        return {"player_id": int(token.split("_")[1])}
    return None

def get_player_by_id(player_id: int) -> Optional[Dict[str, Any]]:
    """Fetch player data from persistence layer."""
    # Placeholder
    return {"id": player_id, "name": f"Player_{player_id}"}

def save_session(player_id: int, session_id: str, expires_at: float) -> None:
    """Persist session for reconnection."""
    # Placeholder
    pass

def delete_session(player_id: int, session_id: str) -> None:
    """Remove session when slot expires or player logs out."""
    # Placeholder
    pass

# ---------- Configuration ----------
HOST = os.getenv("WORLD_HOST", "0.0.0.0")
PORT = int(os.getenv("WORLD_PORT", "8765"))
TICK_RATE = 20  # Hz
TICK_INTERVAL = 1.0 / TICK_RATE
RECONNECT_WINDOW = 30  # seconds

# ---------- Rate Limiting ----------
class RateLimiter:
    """Simple token bucket rate limiter per connection."""
    def __init__(self, max_messages: int = 60, window: float = 1.0):
        self.max = max_messages
        self.window = window
        self.tokens = max_messages
        self.last_refill = time.monotonic()

    def allow(self) -> bool:
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.last_refill = now
        self.tokens = min(self.max, self.tokens + elapsed * (self.max / self.window))
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

# ---------- Room/Zone Management ----------
class Zone:
    """Represents a spatial zone in the arena."""
    def __init__(self, zone_id: str, x_range: tuple, y_range: tuple):
        self.id = zone_id
        self.x_min, self.x_max = x_range
        self.y_min, self.y_max = y_range
        self.players: Set[int] = set()  # player_ids

    def contains(self, x: float, y: float) -> bool:
        return self.x_min <= x <= self.x_max and self.y_min <= y <= self.y_max

class Room:
    """Manages players, zones, and interest-based broadcasting."""
    def __init__(self, room_id: str):
        self.id = room_id
        self.players: Dict[int, Dict[str, Any]] = {}  # player_id -> data
        self.zones: Dict[str, Zone] = {}
        self.sessions: Dict[int, str] = {}  # player_id -> active session_id
        self.reconnect_slots: Dict[int, float] = {}  # player_id -> expiry timestamp

    def add_zone(self, zone: Zone):
        self.zones[zone.id] = zone

    def player_join(self, player_id: int, session_id: str) -> bool:
        """Add player to room. Returns True if slot was reserved for reconnection."""
        if player_id in self.players:
            # Already active
            return False
        if player_id in self.reconnect_slots:
            # Reconnection: remove expiry and activate
            del self.reconnect_slots[player_id]
            self.players[player_id] = {"x": 0, "y": 0, "zone": None}
            self.sessions[player_id] = session_id
            return True
        # New join
        self.players[player_id] = {"x": 0, "y": 0, "zone": None}
        self.sessions[player_id] = session_id
        return True

    def player_leave(self, player_id: int):
        """Handle disconnection: keep slot for 30s."""
        if player_id in self.players:
            # Remove from active players but keep slot
            self.reconnect_slots[player_id] = time.monotonic() + RECONNECT_WINDOW
            del self.players[player_id]
            del self.sessions[player_id]
            # Schedule expiration
            asyncio.get_event_loop().call_later(RECONNECT_WINDOW, self._expire_reconnect_slot, player_id)

    def _expire_reconnect_slot(self, player_id: int):
        """Remove player slot after timeout."""
        if player_id in self.reconnect_slots:
            expiry = self.reconnect_slots[player_id]
            if expiry <= time.monotonic():
                del self.reconnect_slots[player_id]
                # Optionally persist logout

    def update_player_position(self, player_id: int, x: float, y: float):
        """Update player position and determine zone membership."""
        if player_id in self.players:
            self.players[player_id]["x"] = x
            self.players[player_id]["y"] = y
            # Determine zone
            new_zone = None
            for zone in self.zones.values():
                if zone.contains(x, y):
                    new_zone = zone.id
                    break
            old_zone = self.players[player_id]["zone"]
            if old_zone != new_zone:
                # Update zone memberships
                if old_zone and old_zone in self.zones:
                    self.zones[old_zone].players.discard(player_id)
                if new_zone and new_zone in self.zones:
                    self.zones[new_zone].players.add(player_id)
                self.players[player_id]["zone"] = new_zone

    def get_visible_players(self, player_id: int) -> Dict[int, Dict[str, Any]]:
        """Return players in same zone (interest management)."""
        if player_id not in self.players:
            return {}
        zone_id = self.players[player_id]["zone"]
        if not zone_id:
            return {}
        visible_ids = self.zones[zone_id].players
        # Include self and all players in zone
        result = {}
        for pid in visible_ids:
            if pid in self.players:
                result[pid] = self.players[pid]
        return result

# ---------- WebSocket Server ----------
class WorldServer:
    def __init__(self):
        self.rooms: Dict[str, Room] = {}
        self.active_connections: Dict[int, WebSocketServerProtocol] = {}  # player_id -> ws
        self._tick_task = None

    async def start(self):
        """Start the WebSocket server and tick loop."""
        self._tick_task = asyncio.create_task(self._tick_loop())
        async with websockets.serve(self._handler, HOST, PORT):
            logging.info(f"World server listening on ws://{HOST}:{PORT}")
            await asyncio.Future()  # run forever

    async def _tick_loop(self):
        """20 Hz loop: broadcast state to all connected clients."""
        while True:
            start = time.monotonic()
            # Broadcast to each room
            for room in self.rooms.values():
                for player_id, ws in list(self.active_connections.items()):
                    if player_id not in room.players:
                        continue
                    visible = room.get_visible_players(player_id)
                    message = {
                        "type": "state",
                        "tick": int(time.time() * TICK_RATE),
                        "players": visible
                    }
                    try:
                        await ws.send(json.dumps(message))
                    except websockets.exceptions.ConnectionClosed:
                        # Will be handled in handler
                        pass
            elapsed = time.monotonic() - start
            sleep_time = TICK_INTERVAL - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

    async def _handler(self, websocket: WebSocketServerProtocol, path: str):
        """Handle a WebSocket connection."""
        # Authenticate
        token = websocket.request_headers.get("Authorization", "").replace("Bearer ", "")
        payload = verify_token(token)
        if not payload:
            await websocket.close(code=4001, reason="Unauthorized")
            return

        player_id = payload["player_id"]
        session_id = f"session_{player_id}_{int(time.time())}"  # generate unique

        # Rate limiter per connection
        limiter = RateLimiter()

        # Determine room (simplified: single room "arena")
        room_id = "arena"
        if room_id not in self.rooms:
            self.rooms[room_id] = Room(room_id)
            # Create zones
            self.rooms[room_id].add_zone(Zone("zone1", (0, 100), (0, 100)))
            self.rooms[room_id].add_zone(Zone("zone2", (100, 200), (0, 100)))
            self.rooms[room_id].add_zone(Zone("zone3", (0, 100), (100, 200)))
            self.rooms[room_id].add_zone(Zone("zone4", (100, 200), (100, 200)))

        room = self.rooms[room_id]

        # Attempt to join (reconnection or new)
        if not room.player_join(player_id, session_id):
            await websocket.close(code=4002, reason="Already connected")
            return

        # Store connection
        self.active_connections[player_id] = websocket
        logging.info(f"Player {player_id} connected with session {session_id}")

        # Send welcome message
        await websocket.send(json.dumps({
            "type": "welcome",
            "player_id": player_id,
            "session_id": session_id,
            "room": room_id
        }))

        try:
            async for raw_message in websocket:
                if not limiter.allow():
                    await websocket.send(json.dumps({"type": "error", "code": 429, "message": "Rate limit exceeded"}))
                    continue

                try:
                    msg = json.loads(raw_message)
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({"type": "error", "code": 400, "message": "Invalid JSON"}))
                    continue

                # Validate message type
                if msg.get("type") == "position":
                    x = msg.get("x")
                    y = msg.get("y")
                    if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                        await websocket.send(json.dumps({"type": "error", "code": 400, "message": "Invalid position"}))
                        continue
                    room.update_player_position(player_id, x, y)
                elif msg.get("type") == "ping":
                    await websocket.send(json.dumps({"type": "pong"}))
                else:
                    await websocket.send(json.dumps({"type": "error", "code": 400, "message": "Unknown message type"}))
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            # Cleanup
            room.player_leave(player_id)
            self.active_connections.pop(player_id, None)
            logging.info(f"Player {player_id} disconnected")

# ---------- Entry Point ----------
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    server = WorldServer()
    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        logging.info("Shutting down")

# ---------- Usage Example ----------
"""
To run:
pip install websockets
python world_server.py

Client example (Python):
import asyncio, websockets, json

async def client():
    async with websockets.connect(
        "ws://localhost:8765",
        extra_headers={"Authorization": "Bearer valid_123"}
    ) as ws:
        # Receive welcome
        print(await ws.recv())
        # Send position
        await ws.send(json.dumps({"type": "position", "x": 50, "y": 50}))
        # Receive state updates
        for _ in range(3):
            print(await ws.recv())

asyncio.run(client())
"""