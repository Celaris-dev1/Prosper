from typing import List, Dict, Any, Optional

from profanity_filter import ProfanityFilter
from rate_limiter import RateLimiter
from storage import MessageStore

class ChatError(Exception):
    """Base exception for chat service errors."""
    pass

class RateLimitExceeded(ChatError):
    """Raised when a user exceeds the rate limit for a channel type."""
    pass

class ChatService:
    """
    Core chat service handling message sending and history retrieval.
    Applies profanity filtering and rate limiting.
    """

    VALID_CHANNEL_TYPES = {'zone', 'party', 'global'}
    MAX_MESSAGE_LENGTH = 1000
    MAX_HISTORY_LIMIT = 100

    def __init__(
        self,
        profanity_filter: Optional[ProfanityFilter] = None,
        rate_limiter: Optional[RateLimiter] = None,
        message_store: Optional[MessageStore] = None
    ):
        self.profanity_filter = profanity_filter or ProfanityFilter()
        self.rate_limiter = rate_limiter or RateLimiter()
        self.message_store = message_store or MessageStore()

    def send_message(
        self,
        user_id: str,
        channel_type: str,
        channel_id: str,
        text: str
    ) -> Dict[str, Any]:
        """
        Send a message to a channel.
        Validates inputs, applies rate limiting and profanity filtering, then stores.
        Returns the stored message.
        """
        self._validate_channel(channel_type, channel_id)
        if not text or not text.strip():
            raise ValueError("Message text cannot be empty")
        if len(text) > self.MAX_MESSAGE_LENGTH:
            raise ValueError(f"Message too long (max {self.MAX_MESSAGE_LENGTH} characters)")

        if not self.rate_limiter.allow(user_id, channel_type):
            raise RateLimitExceeded("Rate limit exceeded for this channel type")

        filtered_text, _ = self.profanity_filter.filter(text)
        return self.message_store.add_message(channel_type, channel_id, user_id, filtered_text)

    def get_history(
        self,
        user_id: str,
        channel_type: str,
        channel_id: str,
        limit: int = 50,
        before_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve message history for a channel.
        Returns up to 'limit' messages, newest first.
        """
        self._validate_channel(channel_type, channel_id)
        if limit < 1 or limit > self.MAX_HISTORY_LIMIT:
            raise ValueError(f"Limit must be between 1 and {self.MAX_HISTORY_LIMIT}")
        return self.message_store.get_messages(channel_type, channel_id, limit, before_id)

    def _validate_channel(self, channel_type: str, channel_id: str) -> None:
        if channel_type not in self.VALID_CHANNEL_TYPES:
            raise ValueError(f"Invalid channel type: {channel_type}")
        if channel_type == 'global' and channel_id != 'global':
            raise ValueError("Global channel must have channel_id 'global'")
        if not channel_id or not channel_id.strip():
            raise ValueError("Channel ID cannot be empty")