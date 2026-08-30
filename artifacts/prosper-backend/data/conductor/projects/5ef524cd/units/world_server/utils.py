"""
Utility functions for authentication, rate limiting, and input validation.
"""
import os
import time
from typing import Optional

import jwt
from collections import defaultdict

# In production, secret from environment variable
JWT_SECRET = os.getenv("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = "HS256"

# Simple in-memory rate limiter: IP -> list of timestamps
_rate_limits = defaultdict(list)
RATE_LIMIT_WINDOW = 10  # seconds
RATE_LIMIT_MAX = 10     # connections per window

def verify_token(token: str) -> Optional[str]:
    """Verify JWT and return player_id if valid."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get("sub")
    except jwt.PyJWTError:
        return None

def rate_limit_check(ip: str) -> bool:
    """Check if IP has exceeded connection rate limit."""
    now = time.time()
    # Clean old timestamps
    _rate_limits[ip] = [t for t in _rate_limits[ip] if now - t < RATE_LIMIT_WINDOW]
    if len(_rate_limits[ip]) >= RATE_LIMIT_MAX:
        return False
    _rate_limits[ip].append(now)
    return True