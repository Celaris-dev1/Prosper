"""Data models for the chat service."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4


@dataclass
class Message:
    """A chat message."""
    sender_id: str
    content: str
    channel: str = "global"
    id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "sender_id": self.sender_id,
            "content": self.content,
            "channel": self.channel,
            "timestamp": self.timestamp.isoformat(),
        }