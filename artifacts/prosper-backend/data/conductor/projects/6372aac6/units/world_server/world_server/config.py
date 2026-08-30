import os

class Config:
    """Central configuration for the world server."""
    TICK_RATE = int(os.getenv("WORLD_TICK_RATE", "20"))  # Hz
    RECONNECT_HOLD_SECONDS = int(os.getenv("RECONNECT_HOLD_SECONDS", "30"))
    MAX_MESSAGE_SIZE = int(os.getenv("MAX_MESSAGE_SIZE", "4096"))  # bytes
    MAX_CONNECTIONS_PER_IP = int(os.getenv("MAX_CONNECTIONS_PER_IP", "10"))
    RATE_LIMIT_MESSAGES = int(os.getenv("RATE_LIMIT_MESSAGES", "60"))  # per minute
    RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "60"))  # seconds
    AUTH_SERVER_URL = os.getenv("AUTH_SERVER_URL", "http://auth-server:8080")
    # In production, this would be a secret from environment; here we use a placeholder.
    JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-me")
    # Room configuration
    DEFAULT_ROOM_CAPACITY = int(os.getenv("DEFAULT_ROOM_CAPACITY", "100"))
    ROOM_TTL_SECONDS = int(os.getenv("ROOM_TTL_SECONDS", "300"))  # empty room cleanup

    @classmethod
    def validate(cls):
        if cls.TICK_RATE <= 0:
            raise ValueError("TICK_RATE must be positive")
        if cls.RECONNECT_HOLD_SECONDS < 0:
            raise ValueError("RECONNECT_HOLD_SECONDS cannot be negative")
        if cls.MAX_MESSAGE_SIZE <= 0:
            raise ValueError("MAX_MESSAGE_SIZE must be positive")
        if cls.RATE_LIMIT_MESSAGES <= 0:
            raise ValueError("RATE_LIMIT_MESSAGES must be positive")
        if cls.RATE_LIMIT_WINDOW <= 0:
            raise ValueError("RATE_LIMIT_WINDOW must be positive")
        if cls.DEFAULT_ROOM_CAPACITY <= 0:
            raise ValueError("DEFAULT_ROOM_CAPACITY must be positive")
        if cls.ROOM_TTL_SECONDS <= 0:
            raise ValueError("ROOM_TTL_SECONDS must be positive")
        return True