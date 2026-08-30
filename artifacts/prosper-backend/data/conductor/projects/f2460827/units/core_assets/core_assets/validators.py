import re
from pathlib import Path
from typing import Optional

from .models import AssetPaths

# Allowed base directory for assets
_BASE_ASSET_DIR = Path("res://assets")

# Regex to prevent path traversal (e.g., "../", "//", etc.)
_PATH_TRAVERSAL_PATTERN = re.compile(r'(\.\.|//|~|\\|\x00)')

def sanitize_asset_path(raw_path: str) -> str:
    """Sanitize a raw asset path by removing potentially dangerous sequences."""
    if not isinstance(raw_path, str):
        raise TypeError("Asset path must be a string")
    sanitized = _PATH_TRAVERSAL_PATTERN.sub("", raw_path)
    return sanitized.strip("/")

def validate_asset_path(path: str, allowed_base: Path = _BASE_ASSET_DIR) -> bool:
    """
    Validate that an asset path:
    1. Does not contain path traversal sequences.
    2. Resolves to a subpath of the allowed base directory.
    """
    if not isinstance(path, str):
        raise TypeError("Asset path must be a string")

    sanitized = sanitize_asset_path(path)
    full_path = (allowed_base / sanitized).resolve()

    # Ensure the resolved path is within the allowed base directory
    try:
        full_path.relative_to(allowed_base.resolve())
    except ValueError:
        return False

    return True

def get_validated_asset_path(asset_key: str) -> Optional[str]:
    """
    Get a validated asset path from AssetPaths by key name.
    Returns None if the key does not exist or path is invalid.
    """
    try:
        path = getattr(AssetPaths(), asset_key)
    except AttributeError:
        return None

    if validate_asset_path(path):
        return path
    return None