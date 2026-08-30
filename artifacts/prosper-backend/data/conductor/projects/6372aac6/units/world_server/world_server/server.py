import asyncio
import json
import time
import uuid
from typing import Dict, Optional, Set
import websockets
from websockets.exceptions import ConnectionClosed

from .config import Config
from .room_manager import RoomManager
from .interest_manager import InterestManager

class ClientSession:
    """Represents a connected client session."""
    def __init__(self, session_id: str, websocket, room_id: str):
        self.session_id = session_id
        self.websocket = websocket
        self.room_id = room_id
        self.connected_at = time.time()
        self.last_seen = time.time()
        self.message_count = 0
        self.rate_limit_start = time.time()

    async def send(self, message: dict) -> None:
        try:
            await self.websocket.send(json.dumps(message))
        except ConnectionClosed:
            # Will be handled by the main loop
            pass

    def is_rate_limited(self) -> bool:
        """Simple sliding window rate limiter."""
        now = time.time()
        if now - self.rate_limit_start >= Config.RATE_LIMIT_WINDOW:
            self.rate_limit_start = now
            self.message_count = 0
        self.message_count += 1
        return self.message_count > Config.RATE_LIMIT_MESSAGES

class WorldServer:
    def __init__(self):
        self.room_manager = RoomManager()
        self.interest_manager = InterestManager()
        self.sessions: Dict[str, ClientSession] = {}  # session_id -> ClientSession
        self.reconnect_slots: Dict[str, float] = {}  # session_id -> expiry timestamp
        self.lock = asyncio.Lock()
        self.tick_task: Optional[asyncio.Task] = None

    async def start(self, host: str = "0.0.0.0", port: int = 8765):
        """Start the WebSocket server and tick loop."""
        Config.validate()
        self.tick_task = asyncio.create_task(self._tick_loop())
        async with websockets.serve(self._handle_connection, host, port,
                                    max_size=Config.MAX_MESSAGE_SIZE):
            print(f"World server listening on {host}:{port}")
            await asyncio.Future()  # run forever

    async def _handle_connection(self, websocket, path: str):
        """Handle a new WebSocket connection."""
        # Extract session token from query string (e.g., ?token=...)
        query = websocket.request.path.split("?", 1)[-1] if "?" in websocket.request.path else ""
        params = dict(pair.split("=") for pair in query.split("&") if "=" in pair)
        token = params.get("token", "")
        if not token:
            await websocket.close(code=4001, reason="Missing token")
            return

        # Validate token (mock: accept any non-empty token; in production call auth_server)
        # TODO: Replace with actual JWT validation using auth_server
        if not self._validate_token(token):
            await websocket.close(code=4001, reason="Invalid token")
            return

        # Extract session_id from token (in real implementation, decode JWT)
        # For now, use token as session_id (or generate a new one if reconnecting)
        session_id = token  # In production, extract from JWT claims

        # Check if this is a reconnection
        async with self.lock:
            if session_id in self.reconnect_slots:
                # Reconnection within hold window
                del self.reconnect_slots[session_id]
                # Reuse existing session if still present? We'll create a new ClientSession
                # but preserve room and interests from old session if any.
                old_session = self.sessions.get(session_id)
                if old_session:
                    room_id = old_session.room_id
                    # Remove old session (should be disconnected already)
                    await self._remove_session(session_id)
                else:
                    room_id = "default"  # or from token
            else:
                # New session
                session_id = str(uuid.uuid4())  # generate new ID
                room_id = "default"  # could be from token or request

        # Create new session
        session = ClientSession(session_id, websocket, room_id)
        async with self.lock:
            self.sessions[session_id] = session

        # Add to room
        room = await self.room_manager.get_or_create_room(room_id)
        if not await room.add_client(session_id):
            await websocket.close(code=4002, reason="Room full")
            async with self.lock:
                del self.sessions[session_id]
            return

        # Send welcome message
        await session.send({"type": "welcome", "session_id": session_id, "room_id": room_id})

        # Main message loop
        try:
            async for raw_message in websocket:
                if session.is_rate_limited():
                    await session.send({"type": "error", "message": "Rate limit exceeded"})
                    continue
                try:
                    message = json.loads(raw_message)
                except json.JSONDecodeError:
                    await session.send({"type": "error", "message": "Invalid JSON"})
                    continue
                await self._process_message(session, message)
        except ConnectionClosed:
            pass
        finally:
            # Handle disconnection
            await self._handle_disconnect(session)

    async def _process_message(self, session: ClientSession, message: dict):
        """Process a client message."""
        msg_type = message.get("type")
        if not msg_type:
            await session.send({"type": "error", "message": "Missing message type"})
            return

        if msg_type == "subscribe":
            entity_id = message.get("entity_id")
            if not entity_id or not isinstance(entity_id, str):
                await session.send({"type": "error", "message": "Invalid entity_id"})
                return
            await self.interest_manager.subscribe(session.session_id, entity_id)
            await session.send({"type": "subscribed", "entity_id": entity_id})

        elif msg_type == "unsubscribe":
            entity_id = message.get("entity_id")
            if not entity_id or not isinstance(entity_id, str):
                await session.send({"type": "error", "message": "Invalid entity_id"})
                return
            await self.interest_manager.unsubscribe(session.session_id, entity_id)
            await session.send({"type": "unsubscribed", "entity_id": entity_id})

        elif msg_type == "move":
            # Validate position
            x = message.get("x")
            y = message.get("y")
            z = message.get("z")
            if not all(isinstance(v, (int, float)) for v in (x, y, z)):
                await session.send({"type": "error", "message": "Invalid position"})
                return
            # Broadcast to interested parties (simplified: broadcast to room)
            await self._broadcast_to_room(session.room_id, {
                "type": "entity_moved",
                "session_id": session.session_id,
                "x": x, "y": y, "z": z
            })

        elif msg_type == "ping":
            await session.send({"type": "pong"})

        else:
            await session.send({"type": "error", "message": f"Unknown message type: {msg_type}"})

    async def _broadcast_to_room(self, room_id: str, message: dict):
        """Send a message to all clients in a room."""
        room = await self.room_manager.get_room(room_id)
        if not room:
            return
        clients = await room.get_clients()
        for session_id in clients:
            session = self.sessions.get(session_id)
            if session:
                await session.send(message)

    async def _handle_disconnect(self, session: ClientSession):
        """Handle client disconnection, set reconnect slot."""
        async with self.lock:
            # Remove from room
            room = await self.room_manager.get_room(session.room_id)
            if room:
                await room.remove_client(session.session_id)
            # Remove from sessions
            self.sessions.pop(session.session_id, None)
            # Set reconnect slot
            self.reconnect_slots[session.session_id] = time.time() + Config.RECONNECT_HOLD_SECONDS
            # Clean up interests
            await self.interest_manager.unsubscribe_all(session.session_id)

    async def _remove_session(self, session_id: str):
        """Force remove a session (used during reconnection)."""
        session = self.sessions.get(session_id)
        if session:
            await self._handle_disconnect(session)

    async def _tick_loop(self):
        """20Hz tick loop for game state updates."""
        interval = 1.0 / Config.TICK_RATE
        while True:
            start = time.time()
            await self._tick()
            elapsed = time.time() - start
            sleep_time = max(0, interval - elapsed)
            await asyncio.sleep(sleep_time)

    async def _tick(self):
        """Perform a tick: cleanup expired rooms, broadcast state, etc."""
        # Cleanup expired reconnect slots
        now = time.time()
        async with self.lock:
            expired = [sid for sid, exp in self.reconnect_slots.items() if exp < now]
            for sid in expired:
                del self.reconnect_slots[sid]

        # Cleanup empty rooms
        await self.room_manager.cleanup_expired_rooms()

        # Broadcast heartbeat or state updates (simplified)
        # In a real implementation, this would send entity states to interested clients.
        # For now, we just send a tick message to all connected clients.
        for session in list(self.sessions.values()):
            await session.send({"type": "tick", "timestamp": time.time()})

    def _validate_token(self, token: str) -> bool:
        """Mock token validation. In production, call auth_server."""
        # For development, accept any token that is not empty and has length > 5
        return len(token) > 5

async def main():
    server = WorldServer()
    await server.start()

if __name__ == "__main__":
    asyncio.run(main())