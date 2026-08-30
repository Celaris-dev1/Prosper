"""Core chat logic: channels, profanity filter, rate limiting, and message storage."""
from __future__ import annotations

import re
import time
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Deque, Dict, List, Optional, Tuple


class ChannelType(str, Enum):
    ZONE = "zone"
    PARTY = "party"
    GLOBAL = "global"


@dataclass(frozen=True)
class Message:
    id: str
    channel_type: ChannelType
    channel_id: Optional[str]
    sender_id: str
    content: str
    timestamp: float


class ProfanityFilter:
    """Simple profanity filter that replaces bad words with asterisks."""

    # A small list for demonstration; in production this would be loaded from a config.
    BAD_WORDS = {"badword1", "badword2", "badword3"}

    def __init__(self, bad_words: Optional[set] = None) -> None:
        self.bad_words = bad_words or self.BAD_WORDS
        # Build a regex that matches whole words (case-insensitive)
        pattern = r"\b(" + "|".join(re.escape(w) for w in self.bad_words) + r")\b"
        self._regex = re.compile(pattern, re.IGNORECASE)

    def filter(self, text: str) -> Tuple[str, bool]:
        """Return (filtered_text, contains_profanity)."""
        contains = bool(self._regex.search(text))
        if not contains:
            return text, False

        def replace(match: re.Match) -> str:
            return "*" * len(match.group(0))

        filtered = self._regex.sub(replace, text)
        return filtered, True


class RateLimiter:
    """Sliding-window rate limiter per user per channel."""

    def __init__(self, max_messages: int = 10, window_seconds: float = 60.0) -> None:
        self.max_messages = max_messages
        self.window_seconds = window_seconds
        # key: (user_id, channel_key) -> deque of timestamps
        self._hits: Dict[Tuple[str, str], Deque[float]] = defaultdict(deque)

    def _channel_key(self, channel_type: ChannelType, channel_id: Optional[str]) -> str:
        return f"{channel_type.value}:{channel_id or 'global'}"

    def is_allowed(self, user_id: str, channel_type: ChannelType, channel_id: Optional[str]) -> bool:
        key = self._channel_key(channel_type, channel_id)
        now = time.time()
        dq = self._hits[(user_id, key)]
        # Remove timestamps outside the window
        while dq and dq[0] <= now - self.window_seconds:
            dq.popleft()
        return len(dq) < self.max_messages

    def record(self, user_id: str, channel_type: ChannelType, channel_id: Optional[str]) -> None:
        key = self._channel_key(channel_type, channel_id)
        self._hits[(user_id, key)].append(time.time())


class MessageStore:
    """In-memory message history per channel."""

    def __init__(self, max_history: int = 100) -> None:
        self.max_history = max_history
        # key: (channel_type, channel_id) -> deque of Message
        self._messages: Dict[Tuple[ChannelType, Optional[str]], Deque[Message]] = defaultdict(
            lambda: deque(maxlen=max_history)
        )

    def _channel_key(self, channel_type: ChannelType, channel_id: Optional[str]) -> Tuple[ChannelType, Optional[str]]:
        return (channel_type, channel_id)

    def add(self, message: Message) -> None:
        key = self._channel_key(message.channel_type, message.channel_id)
        self._messages[key].append(message)

    def get_history(
        self,
        channel_type: ChannelType,
        channel_id: Optional[str],
        limit: int = 50,
    ) -> List[Message]:
        key = self._channel_key(channel_type, channel_id)
        dq = self._messages[key]
        # Return the most recent `limit` messages in chronological order
        return list(dq)[-limit:]


class ChatService:
    """High-level service that ties together filtering, rate limiting, and storage."""

    def __init__(
        self,
        profanity_filter: Optional[ProfanityFilter] = None,
        rate_limiter: Optional[RateLimiter] = None,
        message_store: Optional[MessageStore] = None,
    ) -> None:
        self.profanity_filter = profanity_filter or ProfanityFilter()
        self.rate_limiter = rate_limiter or RateLimiter()
        self.message_store = message_store or MessageStore()

    def send_message(
        self,
        sender_id: str,
        channel_type: ChannelType,
        channel_id: Optional[str],
        content: str,
    ) -> Message:
        """Validate, filter, rate-limit, and store a message."""
        if not content or not content.strip():
            raise ValueError("Message content cannot be empty")

        # Rate limiting
        if not self.rate_limiter.is_allowed(sender_id, channel_type, channel_id):
            raise RateLimitExceeded("Rate limit exceeded")

        # Profanity filter
        filtered_content, _ = self.profanity_filter.filter(content)

        message = Message(
            id=str(uuid.uuid4()),
            channel_type=channel_type,
            channel_id=channel_id,
            sender_id=sender_id,
            content=filtered_content,
            timestamp=time.time(),
        )

        self.rate_limiter.record(sender_id, channel_type, channel_id)
        self.message_store.add(message)
        return message

    def get_history(
        self,
        channel_type: ChannelType,
        channel_id: Optional[str],
        limit: int = 50,
    ) -> List[Message]:
        """Return message history for a channel."""
        if limit < 1:
            raise ValueError("limit must be positive")
        return self.message_store.get_history(channel_type, channel_id, limit)


class RateLimitExceeded(Exception):
    """Raised when a user exceeds the rate limit for a channel."""
    pass