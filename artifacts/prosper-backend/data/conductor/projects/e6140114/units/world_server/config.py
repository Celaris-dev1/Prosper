import os

def get_config() -> dict:
    """Load configuration from environment variables."""
    return {
        "host": os.getenv("WORLD_HOST", "0.0.0.0"),
        "port": int(os.getenv("WORLD_PORT", "8765")),
        "jwt_secret": os.getenv("JWT_SECRET"),
        "tick_rate": float(os.getenv("TICK_RATE", "20")),
        "reconnect_slot_seconds": int(os.getenv("RECONNECT_SLOT", "30")),
        "rate_limit_window": int(os.getenv("RATE_LIMIT_WINDOW", "60")),
        "rate_limit_max": int(os.getenv("RATE_LIMIT_MAX", "10")),
    }