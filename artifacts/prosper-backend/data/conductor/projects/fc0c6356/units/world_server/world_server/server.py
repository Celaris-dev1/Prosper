"""Main WebSocket server for Sky Colony Defense world server."""
import asyncio
import json
import logging
import time
from typing import Dict, Any, Optional

import websockets
from websockets.server import WebSocketServerProtocol

from .protocol import MessageType, ErrorCode, make_message, parse_message
from .room_manager import RoomManager, Player
from .interest_manager import InterestManager

logger = logging.getLogger(__name__)

# Configuration
TICK_RATE = 20  # Hz
TICK_INTERVAL = 1.0 / TICK_RATE
RECONNECT_HOLD_SECONDS = 30.0
MAX_MESSAGES_PER_SECOND = 20
AUTH_SERVER_URL = "http://auth-server:8080"  # Placeholder, actual URL from env

class WorldServer:
    """WebSocket server that manages rooms, interest, and game tick."""

    def __init__(self, host: str = "0.0.0.0", port: int = 8081):
        self.host = host
        self.port = port
        self.room_manager = RoomManager()
        self.interest_manager = InterestManager()
        self._connections: Dict[str, WebSocketServerProtocol] = {}  # connection_id -> ws
        self._player_by_conn: Dict[str, str] = {}  # connection_id -> player_id
        self._rate_limits: Dict[str, list] = {}  # connection_id -> list of timestamps
        self._running = False

    async def start(self):
        """Start the WebSocket server and tick loop."""
        self._running = True
        async with websockets.serve(self._handle_connection, self.host, self.port):
            logger.info(f"World server listening on {self.host}:{self.port}")
            await self._tick_loop()

    async def _tick_loop(self):
        """Run at 20Hz to update game state and broadcast updates."""
        while self._running:
            start = time.monotonic()
            await self._update_game_state()
            await self._broadcast_updates()
            elapsed = time.monotonic() - start
            sleep_time = TICK_INTERVAL - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

    async def _update_game_state(self):
        """Placeholder for game logic updates (turrets, enemies, etc.)."""
        # In a real implementation, this would update entity positions, run AI, etc.
        # For now, we just clean up expired reconnect slots.
        self.room_manager.cleanup_expired_slots()

    async def _broadcast_updates(self):
        """Send entity updates to interested players."""
        # For each room, gather all entities and send to players who are interested.
        # This is a simplified version; in production we'd use spatial hashing.
        for room_id, room in self.room_manager._rooms.items():
            if not room.entities:
                continue
            # Build a snapshot of all entities in the room
            entity_snapshot = {
                eid: entity for eid, entity in room.entities.items()
            }
            # For each player in the room, compute interest and send
            for player_id in list(room.players.keys()):
                interested = self.interest_manager.get_interested_entities(player_id, entity_snapshot)
                if not interested:
                    continue
                # Build update message with only interested entities
                update_data = {
                    "room_id": room_id,
                    "entities": {eid: entity_snapshot[eid] for eid in interested}
                }
                msg = make_message(MessageType.ENTITY_UPDATE, update_data)
                await self._send_to_player(player_id, msg)

    async def _handle_connection(self, websocket: WebSocketServerProtocol, path: str):
        """Handle a new WebSocket connection."""
        connection_id = str(id(websocket))  # Simple unique ID
        self._connections[connection_id] = websocket
        self._rate_limits[connection_id] = []
        logger.info(f"New connection: {connection_id}")

        try:
            # Wait for authentication message
            raw = await websocket.recv()
            msg = parse_message(raw)
            if msg["type"] != MessageType.JOIN_ROOM.value:
                await self._send_error(websocket, ErrorCode.AUTH_FAILED, "First message must be join_room")
                return

            data = msg["data"]
            token = data.get("token")
            room_id = data.get("room_id")
            player_id = data.get("player_id")

            if not token or not room_id or not player_id:
                await self._send_error(websocket, ErrorCode.AUTH_FAILED, "Missing token, room_id, or player_id")
                return

            # Validate token with auth server (placeholder)
            if not await self._validate_token(token, player_id):
                await self._send_error(websocket, ErrorCode.AUTH_FAILED, "Invalid token")
                return

            # Create player object
            player = Player(player_id=player_id, token=token, connection_id=connection_id)

            # Try to reconnect to held slot
            if not self.room_manager.try_reconnect(player):
                # New join
                if not self.room_manager.join_room(player, room_id):
                    await self._send_error(websocket, ErrorCode.ROOM_NOT_FOUND, "Room not found or full")
                    return

            # Register interest
            self.interest_manager.register_player(player_id, room_id)

            # Store mapping
            self._player_by_conn[connection_id] = player_id

            # Send room state
            room = self.room_manager.get_room(room_id)
            if room:
                state_msg = make_message(MessageType.ROOM_STATE, {
                    "room_id": room_id,
                    "players": list(room.players.keys()),
                    "entities": room.entities
                })
                await websocket.send(json.dumps(state_msg))

            # Notify other players in room
            await self._broadcast_player_joined(player_id, room_id)

            # Main message loop
            async for raw_msg in websocket:
                if not self._check_rate_limit(connection_id):
                    await self._send_error(websocket, ErrorCode.RATE_LIMITED, "Too many messages")
                    continue
                try:
                    msg = parse_message(raw_msg)
                    await self._handle_message(connection_id, msg)
                except ValueError as e:
                    await self._send_error(websocket, ErrorCode.INVALID_MESSAGE, str(e))

        except websockets.exceptions.ConnectionClosed:
            logger.info(f"Connection closed: {connection_id}")
        finally:
            # Cleanup on disconnect
            player_id = self._player_by_conn.pop(connection_id, None)
            if player_id:
                # Mark player as disconnected and hold slot
                player = self.room_manager._player_room.get(player_id)
                if player:
                    # Actually we need to get the Player object from room
                    room_id = self.room_manager.get_player_room(player_id)
                    if room_id:
                        room = self.room_manager.get_room(room_id)
                        if room and player_id in room.players:
                            player = room.players[player_id]
                            self.room_manager.handle_disconnect(player)
                self.interest_manager.unregister_player(player_id)
            self._connections.pop(connection_id, None)
            self._rate_limits.pop(connection_id, None)

    async def _handle_message(self, connection_id: str, msg: Dict[str, Any]):
        """Process a client message."""
        msg_type = msg["type"]
        data = msg.get("data", {})
        player_id = self._player_by_conn.get(connection_id)
        if not player_id:
            return

        if msg_type == MessageType.PING.value:
            await self._send_to_player(player_id, make_message(MessageType.PONG, {"time": time.time()}))
        elif msg_type == MessageType.PLAYER_ACTION.value:
            # Validate action data
            action = data.get("action")
            if not isinstance(action, str) or len(action) > 100:
                await self._send_error_to_player(player_id, ErrorCode.INVALID_MESSAGE, "Invalid action")
                return
            # Process action (placeholder)
            logger.info(f"Player {player_id} action: {action}")
        elif msg_type == MessageType.LEAVE_ROOM.value:
            self.room_manager.leave_room(player_id)
            self.interest_manager.unregister_player(player_id)
            # Send confirmation
            await self._send_to_player(player_id, make_message(MessageType.LEAVE_ROOM, {"status": "ok"}))
        else:
            await self._send_error_to_player(player_id, ErrorCode.INVALID_MESSAGE, "Unsupported message type")

    async def _send_to_player(self, player_id: str, msg: Dict[str, Any]):
        """Send a message to a player's connection."""
        # Find connection_id for player
        for conn_id, pid in self._player_by_conn.items():
            if pid == player_id:
                ws = self._connections.get(conn_id)
                if ws:
                    await ws.send(json.dumps(msg))
                return

    async def _send_error_to_player(self, player_id: str, code: ErrorCode, message: str):
        await self._send_to_player(player_id, make_message(MessageType.ERROR, {
            "code": code.value,
            "message": message
        }))

    async def _send_error(self, websocket: WebSocketServerProtocol, code: ErrorCode, message: str):
        await websocket.send(json.dumps(make_message(MessageType.ERROR, {
            "code": code.value,
            "message": message
        })))

    async def _broadcast_player_joined(self, player_id: str, room_id: str):
        """Notify other players in the room that a new player joined."""
        room = self.room_manager.get_room(room_id)
        if not room:
            return
        for other_pid in room.players:
            if other_pid != player_id:
                await self._send_to_player(other_pid, make_message(MessageType.PLAYER_JOINED, {
                    "player_id": player_id
                }))

    def _check_rate_limit(self, connection_id: str) -> bool:
        """Simple rate limiting: max messages per second."""
        now = time.monotonic()
        timestamps = self._rate_limits.get(connection_id, [])
        # Remove timestamps older than 1 second
        timestamps = [t for t in timestamps if now - t < 1.0]
        if len(timestamps) >= MAX_MESSAGES_PER_SECOND:
            return False
        timestamps.append(now)
        self._rate_limits[connection_id] = timestamps
        return True

    async def _validate_token(self, token: str, player_id: str) -> bool:
        """Validate token with auth server. Placeholder implementation."""
        # In production, call auth_server's /validate endpoint.
        # For now, accept any non-empty token.
        return bool(token and player_id)

    async def stop(self):
        """Stop the server."""
        self._running = False


def main():
    logging.basicConfig(level=logging.INFO)
    server = WorldServer()
    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        asyncio.run(server.stop())


if __name__ == "__main__":
    main()