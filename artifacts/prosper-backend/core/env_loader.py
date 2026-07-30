"""
Environment Loader - Smart env var loading with validation
Loads from .env and validates all required variables.
"""

import os
from pathlib import Path
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

from core.setup_config import PROSPER_VARIABLES, get_required_vars


class EnvLoader:
    """Load and validate environment variables."""

    @staticmethod
    def load_from_file(env_file: Path = Path(".env")) -> Dict[str, str]:
        """Load env vars from file."""
        if not env_file.exists():
            return {}

        config = {}
        try:
            with open(env_file) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        if "=" in line:
                            key, value = line.split("=", 1)
                            # Remove quotes
                            value = value.strip('"\'')
                            config[key.strip()] = value
        except Exception as e:
            logger.error(f"Failed to load {env_file}: {e}")

        return config

    @staticmethod
    def validate_required() -> bool:
        """Validate all required variables are set."""
        missing = []

        for var in get_required_vars():
            value = os.getenv(var.name)
            if not value:
                missing.append(var.name)

        if missing:
            logger.warning(f"Missing required vars: {missing}")
            return False

        return True

    @staticmethod
    def get_all_vars() -> Dict[str, str]:
        """Get all environment variables as dict."""
        return {
            var.name: os.getenv(var.name, var.default or "")
            for var in PROSPER_VARIABLES
        }

    @staticmethod
    def get_required_vars() -> Dict[str, str]:
        """Get only required variables."""
        return {
            var.name: os.getenv(var.name, var.default or "")
            for var in get_required_vars()
        }


# Convenience functions
def get_env(name: str, default: Optional[str] = None) -> str:
    """Get env var with optional default."""
    return os.getenv(name, default or "")


def get_bool(name: str, default: bool = False) -> bool:
    """Get env var as boolean."""
    return os.getenv(name, str(default)).lower() in ("true", "1", "yes")


def get_int(name: str, default: int = 0) -> int:
    """Get env var as integer."""
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


__all__ = [
    "EnvLoader",
    "get_env",
    "get_bool",
    "get_int",
]
