from datetime import datetime, timezone
from typing import Optional
from models import Message, MessageCreate
import threading

class ChatManager:
    def __init__(self):
        self._messages = []
        self._next_id = 1
        self._lock = threading.Lock()

    def send_message(self, room: str, msg: MessageCreate) -> Message:
        with self._lock:
            message = Message(
                id=self._next_id,
                room=room,
                sender=msg.sender,
                content=msg.content,
                timestamp=datetime.now(timezone.utc)
            )
            self._messages.append(message)
            self._next_id += 1
            return message

    def get_messages(self, room: str, limit: int = 50, before: Optional[int] = None) -> list[Message]:
        with self._lock:
            room_messages = [m for m in self._messages if m.room == room]
            room_messages.sort(key=lambda m: m.id, reverse=True)
            if before is not None:
                room_messages = [m for m in room_messages if m.id < before]
            room_messages = room_messages[:limit]
            room_messages.reverse()
            return room_messages

    def get_last_id(self, room: str) -> Optional[int]:
        with self._lock:
            room_messages = [m for m in self._messages if m.room == room]
            if not room_messages:
                return None
            return max(m.id for m in room_messages)

    def clear(self):
        with self._lock:
            self._messages = []
            self._next_id = 1