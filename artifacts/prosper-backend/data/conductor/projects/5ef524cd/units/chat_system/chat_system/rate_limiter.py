"""
Sliding window rate limiter.
Allows a maximum number of requests in a given time window per key.
"""
import time
from typing import Dict, Tuple, List
from collections import defaultdict, deque

class RateLimiter:
    def __init__(self):
        self._requests: Dict[str, deque] = defaultdict(deque)

    def allow(self, key: str, limit: int, window_seconds: float) -> bool:
        """
        Check if request is allowed. Returns True if under limit.
        key: unique identifier (e.g., player_id + channel)
        limit: max requests per window
        window_seconds: window length in seconds
        """
        now = time.time()
        # Remove timestamps older than window
        dq = self._requests[key]
        while dq and dq[0] <= now - window_seconds:
            dq.popleft()
        if len(dq) >= limit:
            return False
        dq.append(now)
        return True

# Usage example:
# limiter = RateLimiter()
# if limiter.allow("player1:global", 5, 10):
#     # send message