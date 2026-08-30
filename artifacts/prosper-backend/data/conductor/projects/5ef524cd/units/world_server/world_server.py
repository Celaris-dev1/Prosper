"""
World Server - WebSocket server for real-time game state.

Handles player connections, authentication, room assignment, and the 20Hz tick loop.
Implements reconnection with 30-second slot hold.
"""
import asyncio
import json
import logging
import os
import time
from typing import Dict, Optional

import websockets
from websockets.exceptions import ConnectionClosed

from room_manager import RoomManager
from player import Player
from utils import verify_token, rate_limit_check

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TICK_RATE = 20  # Hz
TICK_INTERVAL = 1.0 / TICK_RATE
RECONNECT_SLOT_SECONDS = 30

class WorldServer:
    def __init__(self, host: str = "0.0.0.0", port: int = 8765):
        self.host = host
        self.port = port
        self.room_manager = RoomManager()
        self.players: Dict[str, Player] = {}  # player_id -> Player
        self.reconnect_slots: Dict[str, float] = {}  # player_id -> disconnect timestamp

    async def handler(self, websocket, path):
        """Handle a WebSocket connection."""
        # Rate limit by client IP
        if not rate_limit_check(websocket.remote_address[0]):
            await websocket.close(code=1013, reason="Rate limit exceeded")
            return

        # Authenticate via token in query string or subprotocol
        token = self._extract_token(websocket)
        if not token:
            await websocket.close(code=1008, reason="Missing token")
            return

        player_id = verify_token(token)
        if not player_id:
            await websocket.close(code=1008, reason="Invalid token")
            return

        # Check for reconnection slot
        if player_id in self.reconnect_slots:
            # Reconnect: remove slot, reuse existing player object if still present
            del self.reconnect_slots[player_id]
            player = self.players.get(player_id)
            if player is None:
                # Player object was cleaned up; recreate from DB
                player = await Player.load(player_id)
                self.players[player_id] = player
        else:
            # New connection
            if player_id in self.players:
                # Duplicate connection - reject
                await websocket.close(code=1008, reason="Already connected")
                return
            player = await Player.load(player_id)
            if player is None:
                await websocket.close(code=1008, reason="Player not found")
                return
            self.players[player_id] = player

        # Attach websocket to player
        player.websocket = websocket
        player.connected = True

        # Assign to room based on player's zone
        self.room_manager.add_player(player)

        logger.info(f"Player {player_id} connected from {websocket.remote_address}")

        try:
            # Main message loop
            async for raw_message in websocket:
                try:
                    message = json.loads(raw_message)
                    await self.handle_message(player, message)
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({"type": "error", "error": "Invalid JSON"}))
                except Exception as e:
                    logger.error(f"Error handling message: {e}")
                    await websocket.send(json.dumps({"type": "error", "error": "Internal error"}))
        except ConnectionClosed:
            pass
        finally:
            self.on_disconnect(player)

    async def handle_message(self, player: Player, message: dict):
        """Dispatch incoming messages."""
        msg_type = message.get("type")
        if msg_type == "move":
            # Validate position
            x = message.get("x")
            y = message.get("y")
            if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                await player.send_error("Invalid position")
                return
            player.update_position(x, y)
            # Broadcast to room
            self.room_manager.broadcast_state(player)
        elif msg_type == "chat":
            text = message.get("text", "")
            if len(text) > 200:
                await player.send_error("Chat too long")
                return
            # Sanitize text (basic)
            text = text[:200]
            self.room_manager.broadcast_chat(player, text)
        else:
            await player.send_error(f"Unknown message type: {msg_type}")

    def on_disconnect(self, player: Player):
        """Handle player disconnect with slot hold."""
        player.connected = False
        self.room_manager.remove_player(player)
        # Keep player object for reconnection
        self.reconnect_slots[player.id] = time.time()
        logger.info(f"Player {player.id} disconnected")

    async def tick_loop(self):
        """20Hz loop to broadcast state to all players."""
        while True:
            start = time.time()
            self.room_manager.tick()
            await asyncio.sleep(max(0, TICK_INTERVAL - (time.time() - start)))

    def _extract_token(self, websocket) -> Optional[str]:
        """Extract JWT from query string or subprotocol header."""
        # Check query param 'token'
        path = websocket.path
        if "?" in path:
            query = path.split("?", 1)[1]
            params = dict(pair.split("=") for pair in query.split("&") if "=" in pair)
            if "token" in params:
                return params["token"]
        # Check subprotocol
        if websocket.subprotocol:
            # Assume token is passed as subprotocol
            return websocket.subprotocol[0] if websocket.subprotocol[0] != "chat" else None
        return None

    async def cleanup_slots(self):
        """Periodically remove expired reconnect slots."""
        while True:
            now = time.time()
            expired = [pid for pid, ts in self.reconnect_slots.items() if now - ts > RECONNECT_SLOT_SECONDS]
            for pid in expired:
                del self.reconnect_slots[pid]
                if pid in self.players:
                    # Player didn't reconnect; remove from memory
                    del self.players[pid]
                logger.info(f"Player {pid} slot expired, removed")
            await asyncio.sleep(5)

    async def run(self):
        """Start the server."""
        logger.info(f"Starting world server on {self.host}:{self.port}")
        # Start background tasks
        asyncio.create_task(self.tick_loop())
        asyncio.create_task(self.cleanup_slots())
        async with websockets.serve(self.handler, self.host, self.port, max_size=2**20):
            await asyncio.Future()  # run forever

if __name__ == "__main__":
    server = WorldServer()
    try:
        asyncio.run(server.run())
    except KeyboardInterrupt:
        logger.info("Server stopped")