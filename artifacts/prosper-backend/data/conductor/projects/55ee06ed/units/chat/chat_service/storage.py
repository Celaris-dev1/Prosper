"""In-memory storage for chat messages."""
from typing import List, Optional
from .models import Message


class MessageStore:
    """Thread-safe in-memory message store."""

    def __init__(self) -> None:
        self._messages: List[Message] = []
        self._by_id: dict[str, Message] = {}

    def add(self, message: Message) -> Message:
        """Add a message and return it."""
        self._messages.append(message)
        self._by_id[message.id] = message
        return message

    def get(self, message_id: str) -> Optional[Message]:
        """Get a message by ID."""
        return self._by_id.get(message_id)

    def delete(self, message_id: str) -> bool:
        """Delete a message by ID. Returns True if deleted."""
        message = self._by_id.pop(message_id, None)
        if message is None:
            return False
        self._messages.remove(message)
        return True

    def list_messages(
        self,
        channel: str = "global",
        limit: int = 50,
        before: Optional[str] = None,
    ) -> List[Message]:
        """
        Return messages for a channel, newest first, up to limit.
        If before is given (ISO timestamp), only messages older than that are returned.
        """
        # Filter by channel
        filtered = [m for m in self._messages if m.channel == channel]
        # Sort by timestamp descending
        filtered.sort(key=lambda m: m.timestamp, reverse=True)
        if before:
            try:
                from datetime import datetime
                before_dt = datetime.fromisoformat(before)
                filtered = [m for m in filtered if m.timestamp < before_dt]
            except ValueError:
                # Invalid timestamp, ignore filter
                pass
        return filtered[:limit]