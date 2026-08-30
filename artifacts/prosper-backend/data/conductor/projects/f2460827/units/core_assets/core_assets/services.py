import logging
from pathlib import Path
from typing import Dict, Optional, Union

from .models import AssetPaths, AssetType
from .validators import validate_asset_path, sanitize_asset_path

logger = logging.getLogger(__name__)

class AssetManager:
    """
    Central service for managing and validating game assets.
    Handles loading, fallback, and security checks for asset paths.
    """

    def __init__(self):
        self._asset_cache: Dict[str, bytes] = {}
        self._fallbacks: Dict[AssetType, str] = {
            AssetType.SPRITE: "res://assets/sprites/missing.png",
            AssetType.SOUND: "res://assets/sounds/silent.wav",
            AssetType.FONT: "res://assets/fonts/default.tres",
            AssetType.THEME: "res://assets/theme_default.tres",
        }
        self._paths = AssetPaths()

    def _get_asset_type(self, path: str) -> Optional[AssetType]:
        """Infer asset type from file extension."""
        ext = Path(path).suffix.lower()
        if ext in (".png", ".jpg", ".jpeg"):
            return AssetType.SPRITE
        elif ext in (".wav", ".mp3", ".ogg"):
            return AssetType.SOUND
        elif ext in (".tres", ".ttf"):
            return AssetType.FONT
        elif ext == ".tres" and "theme" in path:
            return AssetType.THEME
        return None

    def load_asset(self, path: str) -> bytes:
        """
        Load an asset from the given path with validation and fallback.
        Raises:
            ValueError: If path is invalid or traversal is detected.
            FileNotFoundError: If asset and fallback are missing.
        """
        if not validate_asset_path(path):
            raise ValueError(f"Invalid or unsafe asset path: {path}")

        sanitized = sanitize_asset_path(path)
        asset_type = self._get_asset_type(sanitized)

        # Try to load the asset
        try:
            # In a real Godot integration, this would use Godot's ResourceLoader
            # For this unit, we simulate loading by returning a dummy byte string
            # Actual implementation would be platform-specific (Godot C#/GDScript)
            if sanitized not in self._asset_cache:
                self._asset_cache[sanitized] = b"dummy_asset_data"
            return self._asset_cache[sanitized]
        except Exception as e:
            logger.warning(f"Failed to load asset {sanitized}: {e}")

        # Fallback logic
        if asset_type and asset_type in self._fallbacks:
            fallback_path = self._fallbacks[asset_type]
            if validate_asset_path(fallback_path):
                logger.info(f"Using fallback for {sanitized}: {fallback_path}")
                return self.load_asset(fallback_path)

        raise FileNotFoundError(f"Asset not found and no fallback available: {sanitized}")

    def get_asset_path(self, asset_key: str) -> str:
        """
        Get a validated asset path by key (e.g., 'player_sprite').
        Returns the fallback path if the primary asset is invalid.
        """
        path = getattr(self._paths, asset_key, None)
        if path and validate_asset_path(path):
            return path
        asset_type = self._get_asset_type(path) if path else None
        if asset_type and asset_type in self._fallbacks:
            return self._fallbacks[asset_type]
        raise ValueError(f"No valid path or fallback for asset key: {asset_key}")