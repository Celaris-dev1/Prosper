import asyncio
import json
import logging
import os
import time
from typing import Optional

import websockets
from websockets.exceptions import ConnectionClosed

from auth import verify_token
from config import get_config
from room_manager import RoomManager

logger = logging.getLogger(__name__)

class WorldServer:
    """Main WebSocket server for world simulation."""

    def __init__(self, config: dict):
        self.config = config
        self.room_manager = RoomManager(config)
        self.connection_attempts = {}  # IP -> (count, window_start)
        self.rate_limit_window = config.get("rate_limit_window", 60)
        self.rate_limit_max = config.get("rate_limit_max", 10)

    async def handler(self, websocket, path: str):
        """Handle a single WebSocket connection."""
        ip = websocket.remote_address[0]
        if not self._allow_connection(ip):
            logger.warning(f"Rate limit exceeded for {ip}")
            await websocket.close(code=4401, reason="Rate limit exceeded")
            return

        # Authenticate
        token = self._extract_token(websocket, path)
        if not token:
            await websocket.close(code=4401, reason="Missing authentication token")
            return
        try:
            player_data = verify_token(token, self.config["jwt_secret"])
        except Exception as e:
            logger.warning(f"Invalid token: {e}")
            await websocket.close(code=4401, reason="Invalid token")
            return

        player_id = player_data.get("player_id")
        if not player_id:
            await websocket.close(code=4401, reason="Invalid player ID")
            return

        # Register player in room manager
        try:
            await self.room_manager.connect_player(player_id, websocket)
        except Exception as e:
            logger.error(f"Failed to connect player {player_id}: {e}")
            await websocket.close(code=1011, reason="Internal error")
            return

        logger.info(f"Player {player_id} connected from {ip}")

        # Handle messages
        try:
            async for raw_message in websocket:
                await self._handle_message(player_id, raw_message)
        except ConnectionClosed as e:
            logger.info(f"Player {player_id} disconnected: {e.code}")
        except Exception as e:
            logger.error(f"Error on connection {player_id}: {e}")
        finally:
            await self.room_manager.disconnect_player(player_id)

    def _extract_token(self, websocket, path: str) -> Optional[str]:
        """Extract JWT from query string or Authorization header."""
        # From query param ?token=
        params = websocket.query_string.decode()
        if "token=" in params:
            token = params.split("token=")[1].split("&")[0]
            if token:
                return token
        # From header
        headers = dict(websocket.request_headers)
        auth_header = headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            return auth_header[7:]
        return None

    def _allow_connection(self, ip: str) -> bool:
        """Simple rate limiting per IP."""
        now = time.time()
        attempts = self.connection_attempts.get(ip)
        if attempts is None:
            self.connection_attempts[ip] = [1, now]
            return True
        count, window_start = attempts
        if now - window_start > self.rate_limit_window:
            self.connection_attempts[ip] = [1, now]
            return True
        if count >= self.rate_limit_max:
            return False
        self.connection_attempts[ip][0] += 1
        return True

    async def _handle_message(self, player_id: str, raw_message: str):
        """Process an incoming message from a player."""
        try:
            msg = json.loads(raw_message)
        except json.JSONDecodeError:
            logger.warning(f"Invalid JSON from player {player_id}")
            return
        # Validate required fields
        if not isinstance(msg, dict) or "type" not in msg:
            logger.warning(f"Malformed message from {player_id}")
            return
        await self.room_manager.process_message(player_id, msg)

    async def run(self):
        """Start the WebSocket server."""
        host = self.config.get("host", "0.0.0.0")
        port = self.config.get("port", 8765)
        logger.info(f"Starting world server on {host}:{port}")
        async with websockets.serve(self.handler, host, port):
            await asyncio.Future()  # run forever

def main():
    logging.basicConfig(level=logging.INFO)
    config = get_config()
    server = WorldServer(config)
    asyncio.run(server.run())

if __name__ == "__main__":
    main()