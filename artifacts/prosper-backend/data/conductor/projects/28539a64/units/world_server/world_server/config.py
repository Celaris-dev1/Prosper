"""Configuration constants for the world server."""
import os

# Network
HOST = os.getenv("WORLD_SERVER_HOST", "0.0.0.0")
PORT = int(os.getenv("WORLD_SERVER_PORT", "8080"))

# Game loop
TICK_RATE = 20  # Hz
TICK_INTERVAL = 1.0 / TICK_RATE

# Reconnection
RECONNECT_TIMEOUT = 30  # seconds

# Interest management
DEFAULT_VIEW_RADIUS = 10.0  # world units

# Message size limit (bytes)
MAX_MESSAGE_SIZE = 4096

# Rate limiting
RATE_LIMIT_TOKENS = 10
RATE_LIMIT_REFILL_PER_SEC = 5.0