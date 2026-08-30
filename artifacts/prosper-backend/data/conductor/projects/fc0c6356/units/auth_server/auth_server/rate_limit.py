import time
from collections import defaultdict
from functools import wraps
from flask import request, jsonify

class RateLimiter:
    def __init__(self):
        self._requests = defaultdict(list)

    def is_allowed(self, key: str, limit: int, window: int) -> bool:
        now = time.time()
        self._requests[key] = [t for t in self._requests[key] if t > now - window]
        if len(self._requests[key]) >= limit:
            return False
        self._requests[key].append(now)
        return True

    def clear(self, key: str):
        self._requests.pop(key, None)

rate_limiter = RateLimiter()

def rate_limit(limit: int, window: int):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            key = request.remote_addr or 'unknown'
            if not rate_limiter.is_allowed(key, limit, window):
                return jsonify({'error': 'Rate limit exceeded'}), 429
            return f(*args, **kwargs)
        return wrapped
    return decorator