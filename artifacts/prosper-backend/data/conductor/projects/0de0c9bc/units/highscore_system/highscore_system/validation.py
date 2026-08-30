"""Validation helpers for highscore entries."""

from datetime import datetime
from typing import Any, Dict, List

from .constants import DATE_FORMAT


def validate_score_entry(entry: Any) -> bool:
    """Return True if entry is a valid score entry dict."""
    if not isinstance(entry, dict):
        return False
    if "score" not in entry or "date" not in entry or "snake_length" not in entry:
        return False
    score = entry.get("score")
    snake_length = entry.get("snake_length")
    date = entry.get("date")
    if not isinstance(score, int) or score < 0:
        return False
    if not isinstance(snake_length, int) or snake_length < 0:
        return False
    if not isinstance(date, str):
        return False
    try:
        datetime.strptime(date, DATE_FORMAT)
    except ValueError:
        return False
    return True


def sanitize_score_entry(entry: Any) -> Dict[str, Any]:
    """Return a cleaned entry or raise ValueError if invalid."""
    if not validate_score_entry(entry):
        raise ValueError("Invalid score entry")
    return {
        "score": int(entry["score"]),
        "date": str(entry["date"]),
        "snake_length": int(entry["snake_length"]),
    }


def is_valid_score_data(data: Any) -> bool:
    """Return True if data is a list of valid score entries."""
    if not isinstance(data, list):
        return False
    return all(validate_score_entry(entry) for entry in data)


def handle_corrupted_data(data: Any) -> List[Dict[str, Any]]:
    """Return a clean list of scores from possibly corrupted data."""
    if not is_valid_score_data(data):
        return []
    return [sanitize_score_entry(entry) for entry in data]