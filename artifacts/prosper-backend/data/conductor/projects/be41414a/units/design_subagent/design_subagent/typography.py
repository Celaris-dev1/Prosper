"""Genre-aware typography selection."""
from typing import Dict
from .genres import SUPPORTED_GENRES

TYPOGRAPHY: Dict[str, Dict] = {
    "fantasy": {
        "font_family": "Georgia, serif",
        "heading_size": 32,
        "body_size": 18,
        "ui_size": 14,
        "weight": "bold",
    },
    "sci-fi": {
        "font_family": "Roboto, sans-serif",
        "heading_size": 28,
        "body_size": 16,
        "ui_size": 12,
        "weight": "normal",
    },
    "horror": {
        "font_family": "Courier New, monospace",
        "heading_size": 36,
        "body_size": 20,
        "ui_size": 16,
        "weight": "bold",
    },
    "cyberpunk": {
        "font_family": "Orbitron, sans-serif",
        "heading_size": 30,
        "body_size": 17,
        "ui_size": 13,
        "weight": "bold",
    },
    "steampunk": {
        "font_family": "Playfair Display, serif",
        "heading_size": 34,
        "body_size": 19,
        "ui_size": 15,
        "weight": "normal",
    },
    "post-apocalyptic": {
        "font_family": "Impact, sans-serif",
        "heading_size": 40,
        "body_size": 22,
        "ui_size": 18,
        "weight": "bold",
    },
}


def get_typography(genre: str) -> Dict:
    """Return typography settings for a given genre."""
    if genre not in SUPPORTED_GENRES:
        raise ValueError(f"Unsupported genre: {genre}. Supported: {sorted(SUPPORTED_GENRES)}")
    return TYPOGRAPHY[genre]