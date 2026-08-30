import json
import os
from typing import List, Dict, Any

# Define the file path for storing scores.
# In a real application, this might be configurable via environment variables
# or a dedicated configuration system.
_SCORE_FILE_PATH = os.environ.get("SCORE_FILE_PATH", "scores.json")

class ScoreRepositoryError(Exception):
    """Custom exception for repository-related errors."""
    pass

def _load_scores_from_file() -> List[Dict[str, Any]]:
    """
    Loads all scores from the JSON file.
    Returns an empty list if the file does not exist or is empty/invalid.
    """
    if not os.path.exists(_SCORE_FILE_PATH):
        return []
    try:
        with open(_SCORE_FILE_PATH, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            if not content:
                return []
            scores = json.loads(content)
            if not isinstance(scores, list):
                raise ScoreRepositoryError("Score file content is not a list.")
            return scores
    except json.JSONDecodeError as e:
        raise ScoreRepositoryError(f"Error decoding scores from file: {e}") from e
    except IOError as e:
        raise ScoreRepositoryError(f"Error reading scores file: {e}") from e

def _save_scores_to_file(scores: List[Dict[str, Any]]) -> None:
    """
    Saves the given list of scores to the JSON file, overwriting existing content.
    """
    try:
        with open(_SCORE_FILE_PATH, 'w', encoding='utf-8') as f:
            json.dump(scores, f, indent=2, ensure_ascii=False)
    except IOError as e:
        raise ScoreRepositoryError(f"Error writing scores to file: {e}") from e

def add_score_entry(score_data: Dict[str, Any]) -> None:
    """
    Adds a new score entry to the file.
    Loads existing scores, appends the new one, and saves the updated list.
    """
    if not isinstance(score_data, dict):
        raise TypeError("score_data must be a dictionary.")

    scores = _load_scores_from_file()
    scores.append(score_data)
    _save_scores_to_file(scores)

def get_all_score_entries() -> List[Dict[str, Any]]:
    """
    Retrieves all score entries from the file.
    """
    return _load_scores_from_file()

def clear_all_score_entries() -> None:
    """
    Clears all score entries by writing an empty list to the file.
    Useful for testing or resetting.
    """
    _save_scores_to_file([])