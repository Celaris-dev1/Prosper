import threading
import time
from typing import Dict, Tuple

class RateLimiter:
    """
    Token-bucket rate limiter per (user_id, channel_type) pair.
    Allows a burst of up to max_tokens, then refills at refill_rate tokens per second.
    """

    def __init__(self, max_tokens: int = 10, refill_rate: float = 1.0):
        """
        Initialize the rate limiter.
        :param max_tokens: Maximum tokens a bucket can hold.
        :param refill_rate: Tokens added per second.
        """
        self.max_tokens = max_tokens
        self.refill_rate = refill_rate
        self._buckets: Dict[Tuple[str, str], Dict[str, float]] = {}
        self._lock = threading.Lock()

    def _get_bucket(self, key: Tuple[str, str]) -> Dict[str, float]:
        with self._lock:
            if key not in self._buckets:
                self._buckets[key] = {
                    'tokens': float(self.max_tokens),
                    'last_refill': time.time()
                }
            return self._buckets[key]

    def allow(self, user_id: str, channel_type: str) -> bool:
        """
        Check if a request from the given user on the given channel type is allowed.
        Consumes one token if allowed.
        """
        key = (user_id, channel_type)
        bucket = self._get_bucket(key)
        with self._lock:
            now = time.time()
            elapsed = now - bucket['last_refill']
            bucket['tokens'] = min(
                self.max_tokens,
                bucket['tokens'] + elapsed * self.refill_rate
            )
            bucket['last_refill'] = now
            if bucket['tokens'] >= 1:
                bucket['tokens'] -= 1
                return True
            return False