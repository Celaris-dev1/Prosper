import asyncio
import json
import time
from urllib.parse import urlparse, parse_qs
from room import Player, RoomManager

class WorldServer:
    def __init__(self, room_manager: RoomManager, slot_hold_seconds: int = 30):
        self.room_manager = room_manager
        self.slot_hold_seconds = slot_hold_seconds
        self.rate_limit_window = 1.0  # seconds
        self.rate_limit_max_messages = 20  # per window

    async def handle_client(self, websocket, path):
        # Parse query parameters
        query = parse_qs(urlparse(path).query)
        token = query.get("token", [""])[0]
        player_id = query.get("player_id", [""])[0]

        # Validate inputs
        if not self._validate_token(token):
            await websocket.send(json.dumps({"type": "error", "data": {"message": "Invalid token"}}))
            await websocket.close()
            return

        if not self._validate_player_id(player_id):
            await websocket.send(json.dumps({"type": "error", "data": {"message": "Invalid player_id"}}))
            await websocket.close()
            return

        # Rate limiting state
        rate_data = {"window_start": time.time(), "count": 0}

        # Try to reconnect to existing player slot
        player = self.room_manager.get_player(player_id)
        if player:
            # Reconnection: replace websocket
            player.websocket = websocket
            player.disconnected = False
            player.last_seen = time.time()
            await websocket.send(json.dumps({"type": "welcome", "data": {"player_id": player_id, "room_id": player.room_id}}))
        else:
            # New player: create and join default room
            player = Player(player_id, websocket)
            room_id = query.get("room_id", ["default"])[0]
            if not self.room_manager.join_room(player, room_id):
                await websocket.send(json.dumps({"type": "error", "data": {"message": "Room not found"}}))
                await websocket.close()
                return
            await websocket.send(json.dumps({"type": "welcome", "data": {"player_id": player_id, "room_id": room_id}}))

        try:
            async for raw_message in websocket:
                # Rate limiting
                now = time.time()
                if now - rate_data["window_start"] > self.rate_limit_window:
                    rate_data["window_start"] = now
                    rate_data["count"] = 0
                rate_data["count"] += 1
                if rate_data["count"] > self.rate_limit_max_messages:
                    await websocket.send(json.dumps({"type": "error", "data": {"message": "Rate limit exceeded"}}))
                    continue

                try:
                    message = json.loads(raw_message)
                except json.JSONDecodeError:
                    await websocket.send(json.dumps({"type": "error", "data": {"message": "Invalid JSON"}}))
                    continue

                await self._handle_message(player, message)
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            # Disconnect: mark player as disconnected and schedule slot hold
            player.disconnected = True
            player.last_seen = time.time()
            asyncio.get_event_loop().call_later(
                self.slot_hold_seconds,
                self._expire_slot,
                player_id
            )

    async def _handle_message(self, player: Player, message: dict):
        msg_type = message.get("type")
        data = message.get("data", {})

        if msg_type == "move":
            # Update player position
            x = data.get("x")
            y = data.get("y")
            z = data.get("z")
            if all(isinstance(v, (int, float)) for v in (x, y, z)):
                player.position = (x, y, z)
            else:
                await player.websocket.send(json.dumps({"type": "error", "data": {"message": "Invalid position"}}))
        elif msg_type == "join_room":
            room_id = data.get("room_id")
            if isinstance(room_id, str) and self.room_manager.join_room(player, room_id):
                await player.websocket.send(json.dumps({"type": "room_joined", "data": {"room_id": room_id}}))
            else:
                await player.websocket.send(json.dumps({"type": "error", "data": {"message": "Cannot join room"}}))
        else:
            await player.websocket.send(json.dumps({"type": "error", "data": {"message": f"Unknown message type: {msg_type}"}}))

    def _validate_token(self, token: str) -> bool:
        # Stub: real validation would call auth_server
        # For now, require token length > 10 and alphanumeric
        return len(token) > 10 and token.isalnum()

    def _validate_player_id(self, player_id: str) -> bool:
        # Player ID must be alphanumeric and length 1-64
        return player_id.isalnum() and 1 <= len(player_id) <= 64

    def _expire_slot(self, player_id: str):
        player = self.room_manager.get_player(player_id)
        if player and player.disconnected:
            self.room_manager.leave_room(player)
            self.room_manager.remove_player(player_id)