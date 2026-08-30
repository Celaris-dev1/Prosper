import asyncio
import time
from typing import Dict, Set, Optional
from .config import Config

class Room:
    """Represents a game zone/room."""
    def __init__(self, room_id: str, capacity: int = Config.DEFAULT_ROOM_CAPACITY):
        self.room_id = room_id
        self.capacity = capacity
        self.clients: Set[str] = set()  # session IDs
        self.last_activity = time.time()
        self.lock = asyncio.Lock()

    async def add_client(self, session_id: str) -> bool:
        """Add a client to the room. Returns False if room is full."""
        async with self.lock:
            if len(self.clients) >= self.capacity:
                return False
            self.clients.add(session_id)
            self.last_activity = time.time()
            return True

    async def remove_client(self, session_id: str) -> None:
        async with self.lock:
            self.clients.discard(session_id)
            self.last_activity = time.time()

    async def get_clients(self) -> Set[str]:
        async with self.lock:
            return set(self.clients)

    async def is_empty(self) -> bool:
        async with self.lock:
            return len(self.clients) == 0

    async def touch(self) -> None:
        async with self.lock:
            self.last_activity = time.time()

class RoomManager:
    """Manages all rooms and their lifecycle."""
    def __init__(self):
        self.rooms: Dict[str, Room] = {}
        self.lock = asyncio.Lock()

    async def get_or_create_room(self, room_id: str) -> Room:
        async with self.lock:
            if room_id not in self.rooms:
                self.rooms[room_id] = Room(room_id)
            return self.rooms[room_id]

    async def remove_room_if_empty(self, room_id: str) -> None:
        async with self.lock:
            room = self.rooms.get(room_id)
            if room and await room.is_empty():
                del self.rooms[room_id]

    async def cleanup_expired_rooms(self) -> None:
        """Remove rooms that have been empty for longer than ROOM_TTL_SECONDS."""
        now = time.time()
        async with self.lock:
            to_remove = []
            for room_id, room in self.rooms.items():
                if await room.is_empty() and (now - room.last_activity) > Config.ROOM_TTL_SECONDS:
                    to_remove.append(room_id)
            for room_id in to_remove:
                del self.rooms[room_id]

    async def get_room(self, room_id: str) -> Optional[Room]:
        async with self.lock:
            return self.rooms.get(room_id)

    async def get_all_rooms(self) -> Dict[str, Room]:
        async with self.lock:
            return dict(self.rooms)