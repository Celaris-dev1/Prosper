"""Persistence for level progression using a JSON file."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

from .models import LevelProgress, PowerUpType


class ProgressStore:
    """Abstract base for progress storage."""

    def load(self) -> LevelProgress:
        raise NotImplementedError

    def save(self, progress: LevelProgress) -> None:
        raise NotImplementedError


class FileProgressStore(ProgressStore):
    """JSON file-based progress store.

    The file is created if it does not exist. The store is safe for
    single-process use; no locking is implemented.
    """

    def __init__(self, file_path: str | os.PathLike[str]) -> None:
        self._path = Path(file_path)

    def load(self) -> LevelProgress:
        """Load progress from the file. Returns a default LevelProgress if missing."""
        if not self._path.exists():
            return LevelProgress()

        try:
            with self._path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            # Corrupt or unreadable file: return default and overwrite on next save
            return LevelProgress()

        # Validate required fields
        if not isinstance(data, dict):
            return LevelProgress()

        current_level = data.get("current_level", 1)
        highest_level = data.get("highest_level", current_level)
        total_score = data.get("total_score", 0)
        unlocked_raw = data.get("unlocked_power_ups", [])
        metadata = data.get("metadata", {})

        # Convert power-up strings to enum
        unlocked: list[PowerUpType] = []
        for item in unlocked_raw:
            try:
                unlocked.append(PowerUpType(item))
            except ValueError:
                continue
        if not unlocked:
            unlocked = [PowerUpType.SLOW_GROWTH, PowerUpType.SHIELD]

        return LevelProgress(
            current_level=current_level,
            highest_level=highest_level,
            total_score=total_score,
            unlocked_power_ups=unlocked,
            metadata=metadata,
        )

    def save(self, progress: LevelProgress) -> None:
        """Save progress to the file, creating parent directories if needed."""
        if not isinstance(progress, LevelProgress):
            raise TypeError("progress must be a LevelProgress instance")

        data = {
            "current_level": progress.current_level,
            "highest_level": progress.highest_level,
            "total_score": progress.total_score,
            "unlocked_power_ups": [p.value for p in progress.unlocked_power_ups],
            "metadata": progress.metadata,
        }

        self._path.parent.mkdir(parents=True, exist_ok=True)
        # Write atomically to avoid corruption
        tmp_path = self._path.with_suffix(self._path.suffix + ".tmp")
        try:
            with tmp_path.open("w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            tmp_path.replace(self._path)
        except OSError as e:
            raise OSError(f"Failed to save progress to {self._path}: {e}") from e