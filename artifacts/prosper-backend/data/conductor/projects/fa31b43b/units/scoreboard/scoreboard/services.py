"""Business logic and storage for the scoreboard."""
import json
import os
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from .models import ScoreEntry


class ScoreboardStorageError(Exception):
    """Raised when storage operations fail."""


class ScoreboardService:
    """Persistent scoreboard backed by a JSON file."""

    def __init__(self, storage_path: Optional[Path] = None) -> None:
        self._lock = threading.RLock()
        self._storage_path = storage_path or Path(
            os.environ.get("SCOREBOARD_STORAGE", "scoreboard.json")
        )
        self._entries: List[ScoreEntry] = []
        self._load()

    def _load(self) -> None:
        """Load entries from disk if the file exists."""
        try:
            if self._storage_path.exists():
                with self._storage_path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                self._entries = [ScoreEntry(**item) for item in data]
        except (json.JSONDecodeError, OSError, ValueError) as exc:
            raise ScoreboardStorageError(f"Failed to load scoreboard: {exc}") from exc

    def _save(self) -> None:
        """Persist entries to disk atomically."""
        try:
            tmp_path = self._storage_path.with_suffix(".tmp")
            with tmp_path.open("w", encoding="utf-8") as f:
                json.dump(
                    [entry.model_dump(mode="json") for entry in self._entries],
                    f,
                    indent=2,
                )
            tmp_path.replace(self._storage_path)
        except OSError as exc:
            raise ScoreboardStorageError(f"Failed to save scoreboard: {exc}") from exc

    def add_score(self, entry: ScoreEntry) -> ScoreEntry:
        """Add a new score entry and persist."""
        with self._lock:
            self._entries.append(entry)
            self._save()
            return entry

    def get_top_scores(self, limit: int = 10) -> List[ScoreEntry]:
        """Return the highest scores, sorted descending, limited to `limit`."""
        with self._lock:
            sorted_entries = sorted(
                self._entries, key=lambda e: (e.score, e.timestamp), reverse=True
            )
            return sorted_entries[:limit]

    def get_player_best(self, player_name: str) -> Optional[ScoreEntry]:
        """Return the best score for a given player, or None if none exist."""
        with self._lock:
            player_entries = [e for e in self._entries if e.player_name == player_name]
            if not player_entries:
                return None
            return max(player_entries, key=lambda e: (e.score, e.timestamp))