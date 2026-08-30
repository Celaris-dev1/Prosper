import time
import threading
from typing import Dict, Tuple, List

# Simple in-memory rate limiter: key = (ip, endpoint) -> list of timestamps
_requests: Dict[Tuple[str, str], List[float]] = {}
_lock = threading.Lock()

def check_rate_limit(ip: str, endpoint: str, limit: int, window_seconds: int) -> bool:
    """
    Return True if the request is allowed, False if rate limit exceeded.
    """
    key = (ip, endpoint)
    now = time.time()
    with _lock:
        timestamps = _requests.get(key, [])
        # Remove timestamps outside the window
        timestamps = [t for t in timestamps if now - t < window_seconds]
        if len(timestamps) >= limit:
            _requests[key] = timestamps
            return False
        timestamps.append(now)
        _requests[key] = timestamps
        return True