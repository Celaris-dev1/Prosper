"""Configuration management using environment variables."""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class GameConfig:
    """Typed game configuration."""
    width: int = 1280
    height: int = 720
    fps: int = 60
    level_dir: str = "levels/"
    log_level: str = "INFO"

    @classmethod
    def from_env(cls) -> "GameConfig":
        """Create config from environment variables with validation."""
        def _get_int(name: str, default: int) -> int:
            raw = os.getenv(name)
            if raw is None:
                return default
            try:
                return int(raw)
            except ValueError:
                raise ValueError(f"Environment variable {name} must be an integer, got '{raw}'")

        width = _get_int("GAME_WIDTH", 1280)
        height = _get_int("GAME_HEIGHT", 720)
        fps = _get_int("GAME_FPS", 60)
        level_dir = os.getenv("LEVEL_DIR", "levels/")
        log_level = os.getenv("LOG_LEVEL", "INFO").upper()

        if width <= 0 or height <= 0 or fps <= 0:
            raise ValueError("Width, height, and FPS must be positive integers")
        if log_level not in {"DEBUG", "INFO", "WARNING", "ERROR"}:
            raise ValueError(f"Invalid LOG_LEVEL: {log_level}")

        return cls(width=width, height=height, fps=fps, level_dir=level_dir, log_level=log_level)