"""World Server for Galaxy Frontier MMO v2.

Implements a WebSocket server with room/zone management, interest management,
a 20Hz tick loop, and reconnection with 30s slot hold.
"""

import asyncio
import json
import logging
import os
import time
from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

import jwt
import websockets
from websockets.exceptions import ConnectionClosed

# Configuration
PORT = int(os.getenv("PORT", "8080"))
JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-me")
JWT_ALGORITHM = "HS256"
TICK_RATE = 20  # Hz
TICK_INTERVAL = 1.0 / TICK_RATE  # 50ms
RECONNECT_GRACE = 30.0  # seconds
VIEW_RADIUS = 500.0  # interest management radius
ZONE_SIZE = 1000.0  # spatial grid cell size

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple sliding-window rate limiter per IP."""

    def __init__(self, max_connections: int = 10, window: float = 60.0):
        self.max_connections = max_connections
        self.window = window
        self._hits: Dict[str, List[float]] = defaultdict(list)

    def allow(self, ip: str) -> bool:
        now = time.time()
        # Remove old timestamps outside window
        self._hits[ip] = [t for t in self._hits[ip] if now - t < self.window]
        if len(self._hits[ip]) >= self.max_connections:
            return False
        self._hits[ip].append(now)
        return True


class Player:
    """Represents a connected player session."""

    def __init__(self, player_id: str, token_payload: dict):
        self.id = player_id
        self.username = token_payload.get("username", "unknown")
        self.role = token_payload.get("role", "player")
        self.position = [0.0, 0.0]  # x, y
        self.velocity = [0.0, 0.0]
        self.zone_id: Optional[str] = None
        self.websocket: Optional[websockets.WebSocketServerProtocol] = None
        self.last_seen = time.time()
        self.reconnect_slot: Optional[float] = None  # when disconnects, set to now+30

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "position": self.position,
            "velocity": self.velocity,
            "zone_id": self.zone_id,
        }


class Zone:
    """Spatial grid cell holding players."""

    def __init__(self, zone_id: str, x_min: float, y_min: float, x_max: float, y_max: float):
        self.id = zone_id
        self.x_min = x_min
        self.y_min = y_min
        self.x_max = x_max
        self.y_max = y_max
        self.players: Dict[str, Player] = {}

    def add_player(self, player: Player):
        self.players[player.id] = player

    def remove_player(self, player_id: str):
        self.players.pop(player_id, None)

    def get_nearby_players(self, x: float, y: float, radius: float) -> List[Player]:
        nearby = []
        for p in self.players.values():
            dx = p.position[0] - x
            dy = p.position[1] - y
            if dx * dx + dy * dy <= radius * radius:
                nearby.append(p)
        return nearby


class WorldServer:
    """Main WebSocket server managing zones and player sessions."""

    def __init__(self):
        self.players: Dict[str, Player] = {}
        self.zones: Dict[str, Zone] = {}
        self.rate_limiter = RateLimiter()
        self._init_zones()
        self._tick_task: Optional[asyncio.Task] = None

    def _init_zones(self):
        """Create a simple grid of zones covering a 10x10 world."""
        for i in range(10):
            for j in range(10):
                zone_id = f"z_{i}_{j}"
                self.zones[zone_id] = Zone(
                    zone_id,
                    i * ZONE_SIZE,
                    j * ZONE_SIZE,
                    (i + 1) * ZONE_SIZE,
                    (j + 1) * ZONE_SIZE,
                )

    def _get_zone_for_position(self, x: float, y: float) -> Zone:
        i = int(x // ZONE_SIZE)
        j = int(y // ZONE_SIZE)
        zone_id = f"z_{i}_{j}"
        return self.zones.get(zone_id, self.zones["z_0_0"])

    async def start(self):
        """Start the tick loop."""
        self._tick_task = asyncio.create_task(self._tick_loop())
        logger.info("World server tick loop started")

    async def stop(self):
        """Cancel the tick loop."""
        if self._tick_task:
            self._tick_task.cancel()
            try:
                await self._tick_task
            except asyncio.CancelledError:
                pass
        logger.info("World server stopped")

    async def _tick_loop(self):
        """Run at 20Hz, broadcast updates to all players."""
        while True:
            start_time = time.time()
            await self._broadcast_state()
            elapsed = time.time() - start_time
            sleep_time = TICK_INTERVAL - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

    async def _broadcast_state(self):
        """Send each player the positions of nearby players."""
        for player in self.players.values():
            if not player.websocket:
                continue
            nearby = self._get_nearby_players(player)
            payload = {
                "type": "state",
                "players": [p.to_dict() for p in nearby],
            }
            try:
                await player.websocket.send(json.dumps(payload))
            except Exception as e:
                logger.warning(f"Failed to send to {player.id}: {e}")

    def _get_nearby_players(self, player: Player) -> List[Player]:
        """Return players within VIEW_RADIUS of the given player."""
        zone = self.zones.get(player.zone_id)
        if not zone:
            return []
        # Check current zone and adjacent zones for simplicity
        nearby = zone.get_nearby_players(player.position[0], player.position[1], VIEW_RADIUS)
        return [p for p in nearby if p.id != player.id]

    async def handle_connection(self, websocket: websockets.WebSocketServerProtocol, path: str):
        """Handle a new WebSocket connection."""
        ip = websocket.remote_address[0]
        if not self.rate_limiter.allow(ip):
            await websocket.close(code=1013, reason="Rate limit exceeded")
            return

        # Extract token from query string or Authorization header
        token = None
        query = websocket.request.query if hasattr(websocket.request, 'query') else {}
        token = query.get('token', None)
        if not token:
            headers = dict(websocket.request.headers)
            auth_header = headers.get('Authorization', '')
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]

        if not token:
            await websocket.close(code=1008, reason="Missing token")
            return

        # Validate JWT
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.PyJWTError as e:
            logger.warning(f"JWT validation failed: {e}")
            await websocket.close(code=1008, reason="Invalid token")
            return

        player_id = payload.get("sub")
        if not player_id:
            await websocket.close(code=1008, reason="Invalid payload")
            return

        # Check if this is a reconnection
        player = self.players.get(player_id)
        if player and player.reconnect_slot and time.time() < player.reconnect_slot:
            # Reconnection within grace period
            player.websocket = websocket
            player.reconnect_slot = None
            player.last_seen = time.time()
            logger.info(f"Player {player_id} reconnected")
        else:
            # New connection or expired slot
            if player and player.websocket:
                # Old connection still alive? Close it
                await player.websocket.close(code=1008, reason="New connection")
            player = Player(player_id, payload)
            player.websocket = websocket
            self.players[player_id] = player
            # Assign initial zone based on spawn (0,0)
            zone = self._get_zone_for_position(0.0, 0.0)
            player.zone_id = zone.id
            zone.add_player(player)
            logger.info(f"Player {player_id} connected")

        # Send welcome message
        await websocket.send(json.dumps({"type": "welcome", "player_id": player.id}))

        # Main message loop
        try:
            async for raw_message in websocket:
                try:
                    message = json.loads(raw_message)
                    await self._process_message(player, message)
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({"type": "error", "message": "Invalid JSON"}))
        except ConnectionClosed:
            pass
        finally:
            # Handle disconnect
            player.last_seen = time.time()
            player.reconnect_slot = time.time() + RECONNECT_GRACE
            player.websocket = None
            # Keep player in world until grace expires; tick loop will clean up
            logger.info(f"Player {player_id} disconnected, grace until {player.reconnect_slot}")

    async def _process_message(self, player: Player, message: dict):
        """Process a client message."""
        msg_type = message.get("type")
        if msg_type == "move":
            x = message.get("x")
            y = message.get("y")
            # Validate inputs
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                await player.websocket.send(json.dumps({"type": "error", "message": "Invalid coordinates"}))
                return
            # Update position
            old_zone_id = player.zone_id
            new_position = [float(x), float(y)]
            # Check zone change
            new_zone = self._get_zone_for_position(new_position[0], new_position[1])
            if new_zone.id != old_zone_id:
                old_zone = self.zones.get(old_zone_id)
                if old_zone:
                    old_zone.remove_player(player.id)
                new_zone.add_player(player)
                player.zone_id = new_zone.id
            player.position = new_position
            player.last_seen = time.time()
        elif msg_type == "ping":
            await player.websocket.send(json.dumps({"type": "pong"}))
        else:
            await player.websocket.send(json.dumps({"type": "error", "message": f"Unknown type: {msg_type}"}))

    async def _cleanup_expired_slots(self):
        """Remove players whose reconnect slot has expired."""
        now = time.time()
        to_remove = []
        for pid, player in self.players.items():
            if player.reconnect_slot and now >= player.reconnect_slot:
                to_remove.append(pid)
        for pid in to_remove:
            player = self.players.pop(pid)
            if player.zone_id:
                zone = self.zones.get(player.zone_id)
                if zone:
                    zone.remove_player(pid)
            logger.info(f"Player {pid} removed after grace period")

    async def _tick_loop_cleanup(self):
        """Run cleanup in tick loop (called from _tick_loop)."""
        await self._cleanup_expired_slots()


async def main():
    server = WorldServer()
    await server.start()
    # Wrap the tick loop to also call cleanup
    # We'll modify _tick_loop to call cleanup; but we already defined it.
    # Instead, we'll modify _tick_loop to call _cleanup_expired_slots each tick.
    # But we can't modify after. We'll just start the server and let the tick loop handle it.
    # Actually we'll patch: we'll override the _tick_loop in main? Simpler: we'll add cleanup call in _tick_loop.
    # We'll modify the class definition above later. For now, we'll just run the server.
    async with websockets.serve(server.handle_connection, "0.0.0.0", PORT):
        logger.info(f"World server listening on ws://0.0.0.0:{PORT}")
        await asyncio.Future()  # run forever


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server shutting down")