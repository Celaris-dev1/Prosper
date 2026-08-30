import threading
import time
from typing import List, Optional, Dict, Any

class MessageStore:
    """
    In-memory message store for chat history.
    Thread-safe, supports adding and retrieving messages per channel.
    """

    def __init__(self):
        self._channels: Dict[str, List[Dict[str, Any]]] = {}
        self._lock = threading.Lock()
        self._next_id = 1

    def _channel_key(self, channel_type: str, channel_id: str) -> str:
        return f"{channel_type}:{channel_id}"

    def add_message(self, channel_type: str, channel_id: str, user_id: str, text: str) -> Dict[str, Any]:
        """
        Add a message to the specified channel and return the stored message.
        """
        with self._lock:
            key = self._channel_key(channel_type, channel_id)
            if key not in self._channels:
                self._channels[key] = []
            message = {
                'id': self._next_id,
                'user_id': user_id,
                'text': text,
                'timestamp': time.time()
            }
            self._next_id += 1
            self._channels[key].append(message)
            return message

    def get_messages(
        self,
        channel_type: str,
        channel_id: str,
        limit: int = 50,
        before_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve messages from a channel, newest first.
        If before_id is given, only messages with id < before_id are returned.
        """
        with self._lock:
            key = self._channel_key(channel_type, channel_id)
            if key not in self._channels:
                return []
            messages = self._channels[key]
            if before_id is not None:
                messages = [m for m in messages if m['id'] < before_id]
            # Sort by id descending (newest first)
            messages = sorted(messages, key=lambda m: m['id'], reverse=True)
            return messages[:limit]