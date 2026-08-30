"""Main WebSocket server for the world server."""
import asyncio
import json
import time
import uuid
from typing import Dict, Optional

import websockets
from websockets.server import WebSocketServerProtocol

from .config import (
    HOST, PORT, TICK_RATE, TICK_INTERVAL,
    RECONNECT_TIMEOUT, DEFAULT_VIEW_RADIUS,
    MAX_MESSAGE_SIZE, RATE_LIMIT_TOKENS, RATE_LIMIT_REFILL_PER_SEC
)
from .room_manager import RoomManager, Player
from .interest_manager import build_state_update


class RateLimiter:
    """Token bucket rate limiter per connection."""
    def __init__(self, tokens: int, refill_per_sec: float):
        self.capacity = tokens
        self.tokens = tokens
        self.refill_per_sec = refill_per_sec
        self.last_refill = time.time()

    def allow(self) -> bool:
        now = time.time()
        self.tokens = min(
            self.capacity,
            self.tokens + (now - self.last_refill) * self.refill_per_sec
        )
        self.last_refill = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False


class WorldServer:
    def __init__(self):
        self.room_manager = RoomManager()
        self.rate_limiters: Dict[str, RateLimiter] = {}
        # Create a default room
        self.room_manager.create_room("main", width=100.0, height=100.0, zone_size=20.0)

    async def handle_connection(self, websocket: WebSocketServerProtocol, path: str):
        """Handle a new WebSocket connection."""
        # Rate limiter for this connection
        limiter = RateLimiter(RATE_LIMIT_TOKENS, RATE_LIMIT_REFILL_PER_SEC)
        self.rate_limiters[websocket.id] = limiter

        player: Optional[Player] = None
        try:
            # Expect first message to be authentication
            auth_msg = await websocket.recv()
            if len(auth_msg) > MAX_MESSAGE_SIZE:
                await websocket.close(code=1009, reason="Message too large")
                return
            try:
                data = json.loads(auth_msg)
            except json.JSONDecodeError:
                await websocket.close(code=1003, reason="Invalid JSON")
                return

            if data.get("type") != "auth":
                await websocket.close(code=1003, reason="Expected auth message")
                return

            token = data.get("token")
            if not token or not isinstance(token, str):
                await websocket.close(code=1003, reason="Missing token")
                return

            # Validate token (in production, call auth_server)
            if not self.validate_token(token):
                await websocket.close(code=1008, reason="Invalid token")
                return

            # Check for reconnection
            player_id = data.get("player_id")
            if player_id and player_id in self.room_manager.players:
                # Reconnect: reuse existing player object
                player = self.room_manager.players[player_id]
                player.websocket = websocket
                player.connected = True
                self.room_manager.cancel_reconnect(player_id)
            else:
                # New player
                player_id = str(uuid.uuid4())
                player = Player(player_id, token, websocket)
                # Place at random position
                import random
                x = random.uniform(0, 100)
                y = random.uniform(0, 100)
                self.room_manager.add_player(player, "main", x, y)
                player.room_id = "main"

            # Send initial state
            await self.send_state(player)

            # Main message loop
            async for raw_msg in websocket:
                if not limiter.allow():
                    await websocket.send(json.dumps({"type": "error", "message": "Rate limit exceeded"}))
                    continue
                if len(raw_msg) > MAX_MESSAGE_SIZE:
                    await websocket.send(json.dumps({"type": "error", "message": "Message too large"}))
                    continue
                try:
                    msg = json.loads(raw_msg)
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({"type": "error", "message": "Invalid JSON"}))
                    continue

                await self.handle_message(player, msg)

        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            if player:
                # Mark disconnected and schedule reconnection slot
                player.connected = False
                player.last_seen = time.time()
                self.room_manager.schedule_reconnect(player.id, RECONNECT_TIMEOUT)
            # Clean up rate limiter
            self.rate_limiters.pop(websocket.id, None)

    async def handle_message(self, player: Player, msg: dict):
        """Process a client message."""
        msg_type = msg.get("type")
        if msg_type == "move":
            x = msg.get("x")
            y = msg.get("y")
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                await player.websocket.send(json.dumps({"type": "error", "message": "Invalid coordinates"}))
                return
            # Clamp to room bounds
            room = self.room_manager.get_room(player.room_id)
            if room:
                x = max(0, min(room.width, x))
                y = max(0, min(room.height, y))
                self.room_manager.move_player(player, x, y)
                # Broadcast to interested players
                await self.broadcast_state(player)
        elif msg_type == "ping":
            await player.websocket.send(json.dumps({"type": "pong"}))
        else:
            await player.websocket.send(json.dumps({"type": "error", "message": f"Unknown message type: {msg_type}"}))

    async def send_state(self, player: Player):
        """Send current state to a single player."""
        room = self.room_manager.get_room(player.room_id)
        if room:
            state = build_state_update(room, player, DEFAULT_VIEW_RADIUS)
            await player.websocket.send(json.dumps(state))

    async def broadcast_state(self, player: Player):
        """Send state updates to all players who can see the given player."""
        room = self.room_manager.get_room(player.room_id)
        if not room:
            return
        # For simplicity, send to all players in the room (could be optimized)
        for other in room.players.values():
            if other.connected:
                await self.send_state(other)

    async def tick_loop(self):
        """20Hz game loop."""
        while True:
            start = time.time()
            # In a real game, we'd update game state here
            # For now, just keep the loop alive
            elapsed = time.time() - start
            sleep_time = TICK_INTERVAL - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

    def validate_token(self, token: str) -> bool:
        """Validate a token with the auth server (stub)."""
        # In production, call auth_server's /validate endpoint
        # For now, accept any non-empty token
        return bool(token)

    async def start(self):
        """Start the server."""
        async with websockets.serve(
            self.handle_connection,
            HOST,
            PORT,
            max_size=MAX_MESSAGE_SIZE,
            ping_interval=20,
            ping_timeout=20
        ):
            print(f"World server listening on {HOST}:{PORT}")
            await self.tick_loop()


if __name__ == "__main__":
    server = WorldServer()
    asyncio.run(server.start())