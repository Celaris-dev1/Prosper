"""Service layer for managing settings persistence."""

import json
import os
from pathlib import Path
from typing import Optional

from .models import Settings


class SettingsError(Exception):
    """Base exception for settings service."""


class SettingsNotFoundError(SettingsError):
    """Raised when settings file does not exist."""


class SettingsValidationError(SettingsError):
    """Raised when settings data is invalid."""


class SettingsService:
    """Handles loading, saving, and updating user settings.

    Settings are stored as a JSON file. The file path can be injected for
    testing or custom deployment.
    """

    def __init__(self, storage_path: Optional[Path] = None) -> None:
        """Initialize the service with a storage path.

        Args:
            storage_path: Path to the JSON file. Defaults to
                ``~/.snake_eater/settings.json``.
        """
        if storage_path is None:
            home = Path.home()
            storage_path = home / ".snake_eater" / "settings.json"
        self._storage_path = Path(storage_path)

    def load(self) -> Settings:
        """Load settings from disk.

        Returns:
            Settings: The loaded settings.

        Raises:
            SettingsNotFoundError: If the settings file does not exist.
            SettingsValidationError: If the file contains invalid data.
        """
        if not self._storage_path.exists():
            raise SettingsNotFoundError(
                f"Settings file not found at {self._storage_path}"
            )
        try:
            with self._storage_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            return Settings.from_dict(data)
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            raise SettingsValidationError(f"Invalid settings data: {exc}") from exc

    def save(self, settings: Settings) -> None:
        """Persist settings to disk.

        Args:
            settings: The settings to save.
        """
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        with self._storage_path.open("w", encoding="utf-8") as f:
            json.dump(settings.to_dict(), f, indent=2)

    def get_or_default(self) -> Settings:
        """Load settings, returning defaults if file is missing.

        Returns:
            Settings: The loaded settings or a default instance.
        """
        try:
            return self.load()
        except SettingsNotFoundError:
            return Settings()

    def update(self, updates: dict) -> Settings:
        """Apply partial updates to current settings and save.

        Args:
            updates: Dictionary of fields to update.

        Returns:
            Settings: The updated settings.

        Raises:
            SettingsValidationError: If the updates produce invalid settings.
        """
        current = self.get_or_default()
        # Merge updates, converting difficulty string if needed
        merged = current.model_dump()
        merged.update(updates)
        try:
            updated = Settings.from_dict(merged)
        except (ValueError, TypeError) as exc:
            raise SettingsValidationError(f"Invalid settings update: {exc}") from exc
        self.save(updated)
        return updated

    def reset(self) -> Settings:
        """Reset settings to defaults and save.

        Returns:
            Settings: The default settings.
        """
        default = Settings()
        self.save(default)
        return default