"""Storage layer for highscores using a JSON file."""

import json
import os
from typing import List, Dict, Any

from .constants import STORAGE_FILE
from .validation import handle_corrupted_data, sanitize_score_entry


def _read_raw() -> Any:
    """Read raw data from storage file. Returns None if file missing or corrupt."""
    if not os.path.exists(STORAGE_FILE):
        return None
    try:
        with open(STORAGE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def read_highscores() -> List[Dict[str, Any]]:
    """Read and return the list of highscore entries."""
    raw = _read_raw()
    if raw is None:
        return []
    return handle_corrupted_data(raw)


def write_highscores(scores: List[Dict[str, Any]]) -> None:
    """Write the list of scores to storage. Raises OSError on failure."""
    # Validate all entries before writing
    cleaned = [sanitize_score_entry(entry) for entry in scores]
    try:
        with open(STORAGE_FILE, "w", encoding="utf-8") as f:
            json.dump(cleaned, f, indent=2)
    except OSError as e:
        # Simulate quota exceeded or other storage errors
        raise OSError(f"Failed to write highscores: {e}")


def clear_highscores() -> None:
    """Remove the storage file if it exists."""
    try:
        if os.path.exists(STORAGE_FILE):
            os.remove(STORAGE_FILE)
    except OSError as e:
        raise OSError(f"Failed to clear highscores: {e}")