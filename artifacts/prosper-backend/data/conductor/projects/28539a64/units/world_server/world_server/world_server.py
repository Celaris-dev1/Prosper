"""Main WebSocket world server."""
import asyncio
import json
import os
import time
import uuid
from typing import Dict, Optional, Set
import websockets
import jwt
from .game_state import GameState, Player
from .room_manager import RoomManager
from .tick_loop import TickLoop

# Configuration
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret-change-me")
JWT_ALGORITHM = "HS256"
TICK_RATE = 20.0
RECONNECT_TIMEOUT = 30.0
DEFAULT_ZONE = "main"
ZONE_WIDTH = 1000.0
ZONE_HEIGHT = 1000.0
CELL_SIZE = 100.0
INTEREST_RADIUS = 150.0
RATE_LIMIT_MAX = 10  # messages per second
RATE_LIMIT_WINDOW = 1.0


class ClientSession:
    """Represents a connected client."""
    def __init__(self, websocket, player: Player):
        self.websocket = websocket
        self.player = player
        self.connected = True
        self.last_message_time = time.monotonic()
        self.message_count = 0
        self.rate_limit_reset = time.monotonic() + RATE_LIMIT_WINDOW

    def check_rate_limit(self) -> bool:
        """Simple token bucket rate limiter."""
        now = time.monotonic()
        if now >= self.rate_limit_reset:
            self.message_count = 0
            self.rate_limit_reset = now + RATE_LIMIT_WINDOW
        self.message_count += 1
        return self.message_count <= RATE_LIMIT_MAX

    async def send(self, message: dict):
        """Send JSON message to client."""
        if self.connected:
            try:
                await self.websocket.send(json.dumps(message))
            except websockets.ConnectionClosed:
                self.connected = False


class WorldServer:
    """Main server class."""
    def __init__(self, host: str = "0.0.0.0", port: int = 8765):
        self.host = host
        self.port = port
        self.game_state = GameState()
        self.room_manager = RoomManager(self.game_state)
        self.tick_loop = TickLoop(self.game_state, TICK_RATE)
        self.sessions: Dict[str, ClientSession] = {}  # player_id -> session
        self.pending_reconnect: Dict[str, float] = {}  # player_id -> disconnect time
        self._disconnect_tasks: Dict[str, asyncio.Task] = {}

    async def start(self):
        """Start the server."""
        # Create default zone
        self.room_manager.create_zone(DEFAULT_ZONE, ZONE_WIDTH, ZONE_HEIGHT, CELL_SIZE)
        # Start tick loop
        self.tick_loop.on_tick = self._broadcast_state
        await self.tick_loop.start()
        # Start WebSocket server
        async with websockets.serve(self._handle_connection, self.host, self.port):
            print(f"World server listening on ws://{self.host}:{self.port}")
            await asyncio.Future()  # run forever

    async def stop(self):
        """Stop the server."""
        await self.tick_loop.stop()
        for task in self._disconnect_tasks.values():
            task.cancel()
        for session in self.sessions.values():
            session.connected = False
            await session.websocket.close()

    async def _handle_connection(self, websocket, path):
        """Handle a new WebSocket connection."""
        try:
            # Authenticate
            token = await self._authenticate(websocket)
            if not token:
                await websocket.close(code=4001, reason="Authentication failed")
                return

            player_id = token["sub"]
            player_name = token.get("name", "Player")

            # Check for reconnection
            if player_id in self.sessions:
                # Already connected, reject duplicate
                await websocket.close(code=4002, reason="Already connected")
                return

            # Check pending reconnect
            if player_id in self.pending_reconnect:
                # Reconnect within timeout
                player = self.game_state.get_player(player_id)
                if player:
                    # Cancel pending removal
                    task = self._disconnect_tasks.pop(player_id, None)
                    if task:
                        task.cancel()
                    del self.pending_reconnect[player_id]
                    # Reassign connection
                    session = ClientSession(websocket, player)
                    player.connected = True
                    self.sessions[player_id] = session
                    await self._send_welcome(session)
                    await self._handle_messages(session)
                    return

            # New player
            player = Player(player_id, token, player_name)
            self.game_state.add_entity(player)
            self.room_manager.assign_entity_to_zone(player, DEFAULT_ZONE)
            session = ClientSession(websocket, player)
            player.connected = True
            self.sessions[player_id] = session
            await self._send_welcome(session)
            await self._handle_messages(session)

        except websockets.ConnectionClosed:
            pass
        except Exception as e:
            print(f"Connection error: {e}")
            await websocket.close(code=4000, reason="Internal error")

    async def _authenticate(self, websocket) -> Optional[dict]:
        """Authenticate the WebSocket connection via JWT token."""
        try:
            # Expect first message to be {"type": "auth", "token": "..."}
            raw = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            msg = json.loads(raw)
            if msg.get("type") != "auth" or "token" not in msg:
                return None
            token = msg["token"]
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            # Validate required claims
            if "sub" not in payload:
                return None
            return payload
        except (asyncio.TimeoutError, json.JSONDecodeError, jwt.PyJWTError):
            return None

    async def _send_welcome(self, session: ClientSession):
        """Send initial state to client."""
        player = session.player
        nearby = self.room_manager.get_nearby_entities(player, INTEREST_RADIUS)
        state = {
            "type": "welcome",
            "player": player.to_dict(),
            "entities": [e.to_dict() for e in nearby],
            "zone": player.zone_id,
            "tick_rate": TICK_RATE,
        }
        await session.send(state)

    async def _handle_messages(self, session: ClientSession):
        """Process incoming messages from client."""
        async for raw in session.websocket:
            if not session.check_rate_limit():
                await session.send({"type": "error", "message": "Rate limit exceeded"})
                continue
            try:
                msg = json.loads(raw)
                if msg.get("type") == "input":
                    self._process_input(session, msg)
                elif msg.get("type") == "ping":
                    await session.send({"type": "pong"})
                else:
                    await session.send({"type": "error", "message": "Unknown message type"})
            except json.JSONDecodeError:
                await session.send({"type": "error", "message": "Invalid JSON"})

    def _process_input(self, session: ClientSession, msg: dict):
        """Handle player input (movement commands)."""
        player = session.player
        # Validate input
        vx = msg.get("vx", 0.0)
        vy = msg.get("vy", 0.0)
        if not isinstance(vx, (int, float)) or not isinstance(vy, (int, float)):
            return
        # Clamp velocity
        max_speed = 5.0
        speed = (vx**2 + vy**2) ** 0.5
        if speed > max_speed:
            vx = vx / speed * max_speed
            vy = vy / speed * max_speed
        player.vx = vx
        player.vy = vy

    def _broadcast_state(self, dt: float):
        """Broadcast state to all connected clients (called on each tick)."""
        for session in self.sessions.values():
            player = session.player
            # Update position in room manager
            self.room_manager.update_entity_position(player)
            # Get nearby entities
            nearby = self.room_manager.get_nearby_entities(player, INTEREST_RADIUS)
            state = {
                "type": "state",
                "player": player.to_dict(),
                "entities": [e.to_dict() for e in nearby],
                "tick": int(time.time() * TICK_RATE),
            }
            asyncio.create_task(session.send(state))

    async def _handle_disconnect(self, player_id: str):
        """Handle player disconnection with 30s slot hold."""
        session = self.sessions.pop(player_id, None)
        if not session:
            return
        session.connected = False
        player = session.player
        player.connected = False
        player.last_seen = time.time()
        self.pending_reconnect[player_id] = time.time()
        # Schedule removal after timeout
        async def remove_after_timeout():
            await asyncio.sleep(RECONNECT_TIMEOUT)
            if player_id in self.pending_reconnect:
                # Check if still not reconnected
                if player_id not in self.sessions:
                    self.game_state.remove_entity(player_id)
                    self.room_manager.remove_entity(player_id)
                    del self.pending_reconnect[player_id]
        task = asyncio.create_task(remove_after_timeout())
        self._disconnect_tasks[player_id] = task


async def main():
    server = WorldServer()
    try:
        await server.start()
    except KeyboardInterrupt:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(main())