import time
import re
from collections import defaultdict
from typing import List, Optional
from datetime import datetime
from .db import get_connection, Message, ChannelType

# Profanity filter
PROFANITY_WORDS = ["badword1", "badword2", "badword3"]  # placeholder

class ProfanityFilter:
    def __init__(self, words: List[str] = None):
        self.words = words or PROFANITY_WORDS
        self.pattern = re.compile(r'\b(' + '|'.join(re.escape(w) for w in self.words) + r')\b', re.IGNORECASE)

    def filter(self, text: str) -> str:
        return self.pattern.sub(lambda m: '*' * len(m.group(0)), text)

# Rate limiter
class RateLimiter:
    def __init__(self, max_messages: int = 10, window_seconds: int = 60):
        self.max_messages = max_messages
        self.window_seconds = window_seconds
        self._history = defaultdict(list)  # key -> list of timestamps

    def is_allowed(self, key: str) -> bool:
        now = time.time()
        timestamps = self._history[key]
        # Remove old timestamps
        self._history[key] = [t for t in timestamps if now - t < self.window_seconds]
        if len(self._history[key]) >= self.max_messages:
            return False
        self._history[key].append(now)
        return True

# Chat service
class ChatService:
    def __init__(self):
        self.profanity = ProfanityFilter()
        self.rate_limiter = RateLimiter()

    def send_message(self, user_id: str, channel_type: ChannelType, channel_id: Optional[str], content: str) -> Message:
        # Validate channel
        if channel_type == ChannelType.GLOBAL:
            channel_id = None
        elif channel_type in (ChannelType.ZONE, ChannelType.PARTY):
            if not channel_id:
                raise ValueError(f"{channel_type.value} channel requires a channel_id")
        else:
            raise ValueError("Invalid channel type")

        # Rate limit per user per channel
        rate_key = f"{user_id}:{channel_type.value}:{channel_id or 'global'}"
        if not self.rate_limiter.is_allowed(rate_key):
            raise RateLimitExceeded("Rate limit exceeded")

        # Profanity filter
        filtered_content = self.profanity.filter(content)

        # Store in DB
        with get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO messages (user_id, channel_type, channel_id, content) VALUES (?, ?, ?, ?)",
                (user_id, channel_type.value, channel_id, filtered_content)
            )
            conn.commit()
            message_id = cursor.lastrowid
            # Fetch the created message
            row = conn.execute("SELECT * FROM messages WHERE id = ?", (message_id,)).fetchone()
            created_at = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S")
            return Message(
                id=row["id"],
                user_id=row["user_id"],
                channel_type=ChannelType(row["channel_type"]),
                channel_id=row["channel_id"],
                content=row["content"],
                created_at=created_at
            )

    def get_history(self, channel_type: ChannelType, channel_id: Optional[str], limit: int = 50) -> List[Message]:
        if channel_type == ChannelType.GLOBAL:
            channel_id = None
        elif channel_type in (ChannelType.ZONE, ChannelType.PARTY):
            if not channel_id:
                raise ValueError(f"{channel_type.value} channel requires a channel_id")
        else:
            raise ValueError("Invalid channel type")

        with get_connection() as conn:
            if channel_id is None:
                rows = conn.execute(
                    "SELECT * FROM messages WHERE channel_type = ? ORDER BY created_at DESC LIMIT ?",
                    (channel_type.value, limit)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM messages WHERE channel_type = ? AND channel_id = ? ORDER BY created_at DESC LIMIT ?",
                    (channel_type.value, channel_id, limit)
                ).fetchall()
            messages = []
            for row in rows:
                created_at = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S")
                messages.append(Message(
                    id=row["id"],
                    user_id=row["user_id"],
                    channel_type=ChannelType(row["channel_type"]),
                    channel_id=row["channel_id"],
                    content=row["content"],
                    created_at=created_at
                ))
            return messages

class RateLimitExceeded(Exception):
    pass