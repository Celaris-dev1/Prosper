import asyncio
import time
from typing import Dict, List, Set
from collections import defaultdict, deque
from .chat_models import Message, MessageCreate

class RateLimiter:
    def __init__(self, max_requests: int = 10, window_seconds: float = 10.0):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: Dict[str, deque] = defaultdict(deque)

    def is_allowed(self, key: str) -> bool:
        now = time.time()
        q = self._requests[key]
        # Remove old timestamps
        while q and now - q[0] > self.window_seconds:
            q.popleft()
        if len(q) >= self.max_requests:
            return False
        q.append(now)
        return True

class ChatManager:
    def __init__(self, max_history: int = 100, rate_limiter: RateLimiter = None):
        self.max_history = max_history
        self.rate_limiter = rate_limiter or RateLimiter()
        self._rooms: Dict[str, List[Message]] = defaultdict(list)
        self._connections: Dict[str, Set[asyncio.Queue]] = defaultdict(set)
        self._next_id = 0

    async def send_message(self, room_id: str, msg: MessageCreate) -> Message:
        # Rate limit per user per room
        rate_key = f"{room_id}:{msg.user_id}"
        if not self.rate_limiter.is_allowed(rate_key):
            raise PermissionError("Rate limit exceeded")

        message = Message(
            id=self._next_id,
            room_id=room_id,
            user_id=msg.user_id,
            content=msg.content,
            timestamp=time.time()
        )
        self._next_id += 1
        room_messages = self._rooms[room_id]
        room_messages.append(message)
        if len(room_messages) > self.max_history:
            del room_messages[:len(room_messages) - self.max_history]
        await self._broadcast(room_id, message)
        return message

    async def get_messages(self, room_id: str, limit: int = 50) -> List[Message]:
        messages = self._rooms.get(room_id, [])
        return messages[-limit:]

    async def connect(self, room_id: str) -> asyncio.Queue:
        queue = asyncio.Queue(maxsize=100)
        self._connections[room_id].add(queue)
        return queue

    async def disconnect(self, room_id: str, queue: asyncio.Queue):
        self._connections[room_id].discard(queue)
        if not self._connections[room_id]:
            del self._connections[room_id]

    async def _broadcast(self, room_id: str, message: Message):
        for queue in list(self._connections.get(room_id, [])):
            try:
                queue.put_nowait(message)
            except asyncio.QueueFull:
                # Drop for slow consumers
                pass