"""Security helpers: input validation and rate limiting."""
import time
from collections import defaultdict
from functools import wraps
from flask import request, jsonify

# Simple in-memory rate limiter: IP -> list of timestamps
_rate_limits = defaultdict(list)
RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX = 30     # requests per window


def validate_message_input(data: dict) -> tuple[bool, str]:
    """
    Validate the message payload.
    Returns (is_valid, error_message).
    """
    if not isinstance(data, dict):
        return False, "Request body must be a JSON object."

    sender_id = data.get("sender_id")
    content = data.get("content")
    channel = data.get("channel", "global")

    if not isinstance(sender_id, str) or not sender_id.strip():
        return False, "sender_id must be a non-empty string."
    if not isinstance(content, str) or not content.strip():
        return False, "content must be a non-empty string."
    if len(content) > 2000:
        return False, "content must be at most 2000 characters."
    if not isinstance(channel, str) or channel not in {"global", "faction", "whisper"}:
        return False, "channel must be one of: global, faction, whisper."

    return True, ""


def rate_limit(f):
    """Decorator to apply per-IP rate limiting."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        ip = request.remote_addr or "unknown"
        now = time.time()
        # Clean old timestamps
        _rate_limits[ip] = [t for t in _rate_limits[ip] if now - t < RATE_LIMIT_WINDOW]
        if len(_rate_limits[ip]) >= RATE_LIMIT_MAX:
            return jsonify({"error": "Rate limit exceeded. Try again later."}), 429
        _rate_limits[ip].append(now)
        return f(*args, **kwargs)
    return wrapper