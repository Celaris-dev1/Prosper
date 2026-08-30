import time
from functools import wraps
from flask import request, jsonify
from config import Config

# Simple in-memory sliding window: key -> list of timestamps
_requests = {}

def rate_limit(requests_per_window: int = None, window_seconds: int = None):
    """
    Decorator to limit requests per IP.
    Uses a sliding window of timestamps.
    """
    req_limit = requests_per_window or Config.RATE_LIMIT_REQUESTS
    window = window_seconds or Config.RATE_LIMIT_WINDOW_SECONDS

    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            ip = request.remote_addr or "unknown"
            now = time.time()
            key = f"{ip}:{f.__name__}"

            # Clean old timestamps
            timestamps = _requests.get(key, [])
            timestamps = [t for t in timestamps if now - t < window]
            if len(timestamps) >= req_limit:
                return jsonify({"error": "Rate limit exceeded"}), 429
            timestamps.append(now)
            _requests[key] = timestamps
            return f(*args, **kwargs)
        return wrapped
    return decorator