"""World Server package."""
__version__ = "0.1.0"
=== FILE: world_server/config.py ===
"""Configuration constants for the world server."""
import os

# Network
HOST = os.getenv("WORLD_SERVER_HOST", "0.0.0.0")
PORT = int(os.getenv("WORLD_SERVER_PORT", "8765"))

# Tick rate (Hz)
TICK_RATE = 20
TICK_INTERVAL = 1.0 / TICK_RATE

# Reconnection slot hold (seconds)
RECONNECT_HOLD_SECONDS = 30

# Zone dimensions (world units)
ZONE_WIDTH = 1000.0
ZONE_HEIGHT = 1000.0

# Interest management: view radius (world units)
VIEW_RADIUS = 200.0

# Rate limiting: max messages per second per connection
MAX_MESSAGES_PER_SECOND = 20

# Auth server endpoint (mock)
AUTH_SERVER_URL = os.getenv("AUTH_SERVER_URL", "http://localhost:8080/validate")

# Persistence layer endpoint (mock)
PERSISTENCE_URL = os.getenv("PERSISTENCE_URL", "http://localhost:8081/save")
=== FILE: world_server/entity.py ===
"""Entity representation in the world."""
import uuid
import time
from typing import Dict, Any


class Entity:
    """A dynamic object in the world (player, ship, etc.)."""

    def __init__(self, entity_id: str = None, entity_type: str = "ship",
                 x: float = 0.0, y: float = 0.0, vx: float = 0.0, vy: float = 0.0):
        self.id = entity_id or str(uuid.uuid4())
        self.type = entity_type
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.owner_id = None  # player id if owned
        self.zone_id = None
        self.last_update = time.time()
        self.data: Dict[str, Any] = {}

    def to_dict(self) -> Dict[str, Any]:
        """Serialize entity for network transmission."""
        return {
            "id": self.id,
            "type": self.type,
            "x": self.x,
            "y": self.y,
            "vx": self.vx,
            "vy": self.vy,
            "owner_id": self.owner_id,
            "data": self.data,
        }

    def update(self, dt: float):
        """Integrate position based on velocity."""
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.last_update = time.time()

    def distance_to(self, other: "Entity") -> float:
        """Euclidean distance to another entity."""
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5
=== FILE: world_server/zone.py ===
"""Zone management with spatial hashing for interest management."""
import math
from typing import Dict, List, Set
from .entity import Entity
from .config import ZONE_WIDTH, ZONE_HEIGHT, VIEW_RADIUS


class Zone:
    """A rectangular region of the world containing entities."""

    def __init__(self, zone_id: str, width: float = ZONE_WIDTH, height: float = ZONE_HEIGHT):
        self.id = zone_id
        self.width = width
        self.height = height
        self.entities: Dict[str, Entity] = {}
        # Spatial hash: cell size = VIEW_RADIUS
        self.cell_size = VIEW_RADIUS
        self.spatial_hash: Dict[tuple, Set[str]] = {}

    def _cell_coords(self, x: float, y: float) -> tuple:
        """Get spatial hash cell coordinates for a position."""
        return (int(x // self.cell_size), int(y // self.cell_size))

    def add_entity(self, entity: Entity):
        """Add an entity to the zone."""
        self.entities[entity.id] = entity
        entity.zone_id = self.id
        cell = self._cell_coords(entity.x, entity.y)
        self.spatial_hash.setdefault(cell, set()).add(entity.id)

    def remove_entity(self, entity_id: str):
        """Remove an entity from the zone."""
        entity = self.entities.pop(entity_id, None)
        if entity:
            cell = self._cell_coords(entity.x, entity.y)
            if cell in self.spatial_hash:
                self.spatial_hash[cell].discard(entity_id)
                if not self.spatial_hash[cell]:
                    del self.spatial_hash[cell]

    def update_entity_position(self, entity_id: str, new_x: float, new_y: float):
        """Update entity position and spatial hash if cell changed."""
        entity = self.entities.get(entity_id)
        if not entity:
            return
        old_cell = self._cell_coords(entity.x, entity.y)
        new_cell = self._cell_coords(new_x, new_y)
        if old_cell != new_cell:
            self.spatial_hash[old_cell].discard(entity_id)
            if not self.spatial_hash[old_cell]:
                del self.spatial_hash[old_cell]
            self.spatial_hash.setdefault(new_cell, set()).add(entity_id)
        entity.x = new_x
        entity.y = new_y

    def get_entities_in_range(self, x: float, y: float, radius: float) -> List[Entity]:
        """Return all entities within radius of (x,y) using spatial hash."""
        min_cell_x = int((x - radius) // self.cell_size)
        max_cell_x = int((x + radius) // self.cell_size)
        min_cell_y = int((y - radius) // self.cell_size)
        max_cell_y = int((y + radius) // self.cell_size)

        nearby_ids = set()
        for cx in range(min_cell_x, max_cell_x + 1):
            for cy in range(min_cell_y, max_cell_y + 1):
                cell_ids = self.spatial_hash.get((cx, cy), set())
                nearby_ids.update(cell_ids)

        result = []
        for eid in nearby_ids:
            entity = self.entities.get(eid)
            if entity:
                dist = ((entity.x - x) ** 2 + (entity.y - y) ** 2) ** 0.5
                if dist <= radius:
                    result.append(entity)
        return result

    def get_all_entities(self) -> List[Entity]:
        """Return all entities in the zone."""
        return list(self.entities.values())

    def tick(self, dt: float):
        """Update all entities in the zone."""
        for entity in self.entities.values():
            entity.update(dt)
            # Keep within zone bounds (simple bounce)
            if entity.x < 0:
                entity.x = 0
                entity.vx = abs(entity.vx)
            elif entity.x > self.width:
                entity.x = self.width
                entity.vx = -abs(entity.vx)
            if entity.y < 0:
                entity.y = 0
                entity.vy = abs(entity.vy)
            elif entity.y > self.height:
                entity.y = self.height
                entity.vy = -abs(entity.vy)
            # Update spatial hash if needed
            self.update_entity_position(entity.id, entity.x, entity.y)
=== FILE: world_server/world.py ===
"""World manager that holds zones and runs the tick loop."""
import asyncio
import time
from typing import Dict, Optional
from .zone import Zone
from .entity import Entity
from .config import TICK_INTERVAL, RECONNECT_HOLD_SECONDS


class World:
    """Manages all zones and entities, runs the simulation tick."""

    def __init__(self):
        self.zones: Dict[str, Zone] = {}
        self.entities: Dict[str, Entity] = {}
        self._disconnected: Dict[str, asyncio.Task] = {}  # entity_id -> removal task
        self._running = False
        self._tick_task = None

    def create_zone(self, zone_id: str) -> Zone:
        """Create a new zone."""
        zone = Zone(zone_id)
        self.zones[zone_id] = zone
        return zone

    def get_zone(self, zone_id: str) -> Optional[Zone]:
        """Get a zone by ID."""
        return self.zones.get(zone_id)

    def add_entity(self, entity: Entity, zone_id: str):
        """Add an entity to a zone."""
        zone = self.zones.get(zone_id)
        if not zone:
            raise ValueError(f"Zone {zone_id} does not exist")
        zone.add_entity(entity)
        self.entities[entity.id] = entity

    def remove_entity(self, entity_id: str):
        """Remove an entity from the world."""
        entity = self.entities.pop(entity_id, None)
        if entity and entity.zone_id:
            zone = self.zones.get(entity.zone_id)
            if zone:
                zone.remove_entity(entity_id)

    def get_entity(self, entity_id: str) -> Optional[Entity]:
        """Get an entity by ID."""
        return self.entities.get(entity_id)

    def start(self):
        """Start the tick loop."""
        if self._running:
            return
        self._running = True
        self._tick_task = asyncio.create_task(self._tick_loop())

    async def stop(self):
        """Stop the tick loop."""
        self._running = False
        if self._tick_task:
            self._tick_task.cancel()
            try:
                await self._tick_task
            except asyncio.CancelledError:
                pass

    async def _tick_loop(self):
        """Run at fixed rate."""
        while self._running:
            start = time.monotonic()
            self.tick(TICK_INTERVAL)
            elapsed = time.monotonic() - start
            sleep_time = TICK_INTERVAL - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

    def tick(self, dt: float):
        """Advance simulation by dt seconds."""
        for zone in self.zones.values():
            zone.tick(dt)

    def mark_disconnected(self, entity_id: str):
        """Schedule removal of entity after reconnect hold period."""
        if entity_id in self._disconnected:
            return
        task = asyncio.create_task(self._remove_after_hold(entity_id))
        self._disconnected[entity_id] = task

    async def _remove_after_hold(self, entity_id: str):
        """Wait for hold period then remove entity."""
        await asyncio.sleep(RECONNECT_HOLD_SECONDS)
        self.remove_entity(entity_id)
        self._disconnected.pop(entity_id, None)

    def cancel_disconnect(self, entity_id: str):
        """Cancel pending removal for reconnected entity."""
        task = self._disconnected.pop(entity_id, None)
        if task:
            task.cancel()
=== FILE: world_server/auth.py ===
"""Authentication client (mock) - validates tokens via auth_server."""
import aiohttp
from .config import AUTH_SERVER_URL


async def validate_token(token: str) -> dict:
    """
    Validate a token with the auth server.
    Returns a dict with player_id and other claims, or raises AuthError.
    """
    # In production, call auth_server. For now, mock.
    # Simulate a valid token format: "valid_<player_id>"
    if token.startswith("valid_"):
        player_id = token.split("_", 1)[1]
        return {"player_id": player_id, "valid": True}
    raise AuthError("Invalid token")


class AuthError(Exception):
    """Raised when authentication fails."""
    pass
=== FILE: world_server/persistence.py ===
"""Persistence client (mock) - saves/loads player state."""
import aiohttp
from .config import PERSISTENCE_URL


async def save_player_state(player_id: str, state: dict):
    """Save player state to persistence layer."""
    # In production, call persistence_server. For now, mock.
    pass


async def load_player_state(player_id: str) -> dict:
    """Load player state from persistence layer."""
    # In production, call persistence_server. For now, mock.
    return {}
=== FILE: world_server/connection.py ===
"""WebSocket connection handler for the world server."""
import asyncio
import json
import time
from typing import Dict, Optional
import websockets
from .auth import validate_token, AuthError
from .world import World
from .entity import Entity
from .config import MAX_MESSAGES_PER_SECOND, VIEW_RADIUS


class ClientConnection:
    """Handles a single WebSocket connection."""

    def __init__(self, websocket, world: World):
        self.websocket = websocket
        self.world = world
        self.player_id: Optional[str] = None
        self.entity_id: Optional[str] = None
        self.zone_id: Optional[str] = None
        self.authenticated = False
        self._message_times = []  # for rate limiting
        self._send_lock = asyncio.Lock()

    async def handle(self):
        """Main loop for the connection."""
        try:
            # Wait for auth message
            async for raw_message in self.websocket:
                try:
                    message = json.loads(raw_message)
                except json.JSONDecodeError:
                    await self.send_error("Invalid JSON")
                    continue

                if not self.authenticated:
                    if message.get("type") == "auth":
                        await self._authenticate(message)
                    else:
                        await self.send_error("Authentication required")
                    continue

                # Rate limiting
                if not self._rate_limit_ok():
                    await self.send_error("Rate limit exceeded")
                    continue

                await self._handle_message(message)

        except websockets.ConnectionClosed:
            pass
        finally:
            await self._cleanup()

    async def _authenticate(self, message: dict):
        """Validate token and set up player."""
        token = message.get("token", "")
        try:
            auth_data = await validate_token(token)
        except AuthError:
            await self.send_error("Invalid token")
            return

        self.player_id = auth_data["player_id"]
        self.authenticated = True

        # Check if this player has an existing entity (reconnection)
        existing_entity = self.world.get_entity(self.player_id)
        if existing_entity:
            # Reconnection: cancel pending removal and reassign
            self.world.cancel_disconnect(existing_entity.id)
            self.entity_id = existing_entity.id
            self.zone_id = existing_entity.zone_id
            await self.send({"type": "auth_ok", "player_id": self.player_id,
                             "entity_id": self.entity_id, "zone_id": self.zone_id,
                             "reconnected": True})
        else:
            # New player: create entity and assign to a default zone
            # For simplicity, use zone "zone1" if exists, else create it
            zone_id = "zone1"
            if not self.world.get_zone(zone_id):
                self.world.create_zone(zone_id)
            entity = Entity(entity_type="ship", x=0, y=0)
            entity.owner_id = self.player_id
            self.world.add_entity(entity, zone_id)
            self.entity_id = entity.id
            self.zone_id = zone_id
            await self.send({"type": "auth_ok", "player_id": self.player_id,
                             "entity_id": self.entity_id, "zone_id": self.zone_id,
                             "reconnected": False})

        # Start sending state updates to this client
        asyncio.create_task(self._send_state_loop())

    async def _handle_message(self, message: dict):
        """Process a message from the client."""
        msg_type = message.get("type")
        if msg_type == "move":
            # Validate movement input
            dx = message.get("dx", 0)
            dy = message.get("dy", 0)
            if not isinstance(dx, (int, float)) or not isinstance(dy, (int, float)):
                await self.send_error("Invalid movement values")
                return
            # Clamp to reasonable values
            dx = max(-10, min(10, dx))
            dy = max(-10, min(10, dy))
            entity = self.world.get_entity(self.entity_id)
            if entity:
                entity.vx = dx
                entity.vy = dy
        elif msg_type == "chat":
            text = message.get("text", "")
            if len(text) > 200:
                await self.send_error("Chat message too long")
                return
            # Broadcast to nearby players (simplified: all in zone)
            zone = self.world.get_zone(self.zone_id)
            if zone:
                for other in zone.get_all_entities():
                    if other.owner_id and other.owner_id != self.player_id:
                        # In production, send to that player's connection
                        pass
        else:
            await self.send_error("Unknown message type")

    async def _send_state_loop(self):
        """Send periodic state updates to this client."""
        try:
            while True:
                await asyncio.sleep(1.0 / 20)  # 20Hz
                if not self.authenticated:
                    break
                entity = self.world.get_entity(self.entity_id)
                if not entity:
                    break
                zone = self.world.get_zone(self.zone_id)
                if not zone:
                    break
                # Interest management: get entities within view radius
                nearby = zone.get_entities_in_range(entity.x, entity.y, VIEW_RADIUS)
                state = {
                    "type": "state",
                    "tick": time.time(),
                    "entities": [e.to_dict() for e in nearby],
                    "you": entity.id
                }
                await self.send(state)
        except asyncio.CancelledError:
            pass

    async def send(self, data: dict):
        """Send a JSON message to the client."""
        async with self._send_lock:
            try:
                await self.websocket.send(json.dumps(data))
            except websockets.ConnectionClosed:
                pass

    async def send_error(self, message: str):
        """Send an error message."""
        await self.send({"type": "error", "message": message})

    def _rate_limit_ok(self) -> bool:
        """Check if the client is within rate limits."""
        now = time.monotonic()
        # Keep only messages from the last second
        self._message_times = [t for t in self._message_times if now - t < 1.0]
        if len(self._message_times) >= MAX_MESSAGES_PER_SECOND:
            return False
        self._message_times.append(now)
        return True

    async def _cleanup(self):
        """Handle disconnection."""
        if self.entity_id:
            self.world.mark_disconnected(self.entity_id)
        self.authenticated = False
=== FILE: world_server/server.py ===
"""Main WebSocket server entry point."""
import asyncio
import websockets
from .world import World
from .connection import ClientConnection
from .config import HOST, PORT


async def handler(websocket, path):
    """WebSocket handler."""
    world = websocket.world  # injected via server
    connection = ClientConnection(websocket, world)
    await connection.handle()


async def main():
    world = World()
    # Create a default zone
    world.create_zone("zone1")
    world.start()

    async with websockets.serve(handler, HOST, PORT):
        print(f"World server listening on {HOST}:{PORT}")
        await asyncio.Future()  # run forever


if __name__ == "__main__":
    asyncio.run(main())
=== FILE: tests/test_world.py ===
"""Tests for world, zone, and entity."""
import pytest
import asyncio
from world_server.entity import Entity
from world_server.zone import Zone
from world_server.world import World


def test_entity_creation():
    e = Entity(entity_type="ship", x=10, y=20)
    assert e.x == 10
    assert e.y == 20
    assert e.vx == 0
    assert e.vy == 0


def test_entity_update():
    e = Entity(x=0, y=0, vx=1, vy=2)
    e.update(0.5)
    assert e.x == 0.5
    assert e.y == 1.0


def test_zone_add_remove():
    zone = Zone("test")
    e = Entity(x=5, y=5)
    zone.add_entity(e)
    assert len(zone.get_all_entities()) == 1
    zone.remove_entity(e.id)
    assert len(zone.get_all_entities()) == 0


def test_zone_spatial_query():
    zone = Zone("test")
    e1 = Entity(x=10, y=10)
    e2 = Entity(x=15, y=15)
    e3 = Entity(x=100, y=100)
    zone.add_entity(e1)
    zone.add_entity(e2)
    zone.add_entity(e3)
    nearby = zone.get_entities_in_range(10, 10, 20)
    assert len(nearby) == 2
    assert e1 in nearby
    assert e2 in nearby


def test_world_add_entity():
    world = World()
    world.create_zone("z1")
    e = Entity()
    world.add_entity(e, "z1")
    assert world.get_entity(e.id) is e


def test_world_tick():
    world = World()
    world.create_zone("z1")
    e = Entity(x=0, y=0, vx=1, vy=0)
    world.add_entity(e, "z1")
    world.tick(0.1)
    assert e.x == 0.1


@pytest.mark.asyncio
async def test_world_reconnect_hold():
    world = World()
    world.create_zone("z1")
    e = Entity()
    world.add_entity(e, "z1")
    world.mark_disconnected(e.id)
    assert e.id in world.entities
    await asyncio.sleep(31)  # longer than hold
    assert e.id not in world.entities
=== FILE: tests/test_connection.py ===
"""Tests for connection handling."""
import pytest
import asyncio
import json
from unittest.mock import AsyncMock, MagicMock
from world_server.connection import ClientConnection
from world_server.world import World
from world_server.entity import Entity


@pytest.mark.asyncio
async def test_authentication_success():
    world = World()
    world.create_zone("zone1")
    ws = AsyncMock()
    ws.send = AsyncMock()
    conn = ClientConnection(ws, world)
    # Simulate auth message
    await conn._authenticate({"token": "valid_player1"})
    assert conn.authenticated is True
    assert conn.player_id == "player1"
    assert conn.entity_id is not None
    # Check that auth_ok was sent
    sent = ws.send.call_args[0][0]
    data = json.loads(sent)
    assert data["type"] == "auth_ok"


@pytest.mark.asyncio
async def test_authentication_failure():
    world = World()
    ws = AsyncMock()
    ws.send = AsyncMock()
    conn = ClientConnection(ws, world)
    await conn._authenticate({"token": "invalid"})
    assert conn.authenticated is False
    sent = ws.send.call_args[0][0]
    data = json.loads(sent)
    assert data["type"] == "error"


@pytest.mark.asyncio
async def test_reconnection():
    world = World()
    world.create_zone("zone1")
    # First connection
    ws1 = AsyncMock()
    ws1.send = AsyncMock()
    conn1 = ClientConnection(ws1, world)
    await conn1._authenticate({"token": "valid_player1"})
    entity_id = conn1.entity_id
    # Simulate disconnect
    await conn1._cleanup()
    # Second connection with same token
    ws2 = AsyncMock()
    ws2.send = AsyncMock()
    conn2 = ClientConnection(ws2, world)
    await conn2._authenticate({"token": "valid_player1"})
    assert conn2.entity_id == entity_id
    assert conn2.authenticated is True


@pytest.mark.asyncio
async def test_rate_limiting():
    world = World()
    world.create_zone("zone1")
    ws = AsyncMock()
    ws.send = AsyncMock()
    conn = ClientConnection(ws, world)
    await conn._authenticate({"token": "valid_player1"})
    # Send many messages quickly
    for _ in range(25):
        assert conn._rate_limit_ok()
    assert not conn._rate_limit_ok()
=== FILE: tests/__init__.py ===
# Test package
=== FILE: requirements.txt ===
websockets>=10.0
pytest>=7.0
pytest-asyncio>=0.18
aiohttp>=3.8