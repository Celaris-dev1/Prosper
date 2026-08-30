"""HUD layout definitions."""

from typing import Dict, Any

def get_hud_layout(genre: str, screen_width: int, screen_height: int) -> Dict[str, Any]:
    """Return HUD layout parameters for the given genre and screen size."""
    if not isinstance(genre, str) or not genre.strip():
        raise ValueError("Genre must be a non-empty string")
    if not isinstance(screen_width, int) or screen_width <= 0:
        raise ValueError("screen_width must be a positive integer")
    if not isinstance(screen_height, int) or screen_height <= 0:
        raise ValueError("screen_height must be a positive integer")

    # Base layout with relative positions (0-1 scale)
    base = {
        "health_bar": {"x": 0.02, "y": 0.02, "width": 0.2, "height": 0.05},
        "score": {"x": 0.8, "y": 0.02, "width": 0.18, "height": 0.05},
        "minimap": {"x": 0.8, "y": 0.7, "width": 0.18, "height": 0.28},
        "inventory": {"x": 0.02, "y": 0.7, "width": 0.2, "height": 0.28},
    }

    # Adjust for genre-specific tweaks
    genre_tweaks = {
        "fantasy": {"health_bar": {"x": 0.02, "y": 0.02, "width": 0.25, "height": 0.04}},
        "sci-fi": {"score": {"x": 0.75, "y": 0.02, "width": 0.23, "height": 0.06}},
        "horror": {"minimap": {"x": 0.02, "y": 0.7, "width": 0.2, "height": 0.28}},
        "casual": {"inventory": {"x": 0.02, "y": 0.75, "width": 0.25, "height": 0.2}},
        "retro": {"health_bar": {"x": 0.02, "y": 0.02, "width": 0.15, "height": 0.03}},
    }

    layout = base.copy()
    if genre.lower() in genre_tweaks:
        for key, value in genre_tweaks[genre.lower()].items():
            layout[key].update(value)

    # Convert relative to absolute pixel coordinates
    absolute_layout = {}
    for element, rel in layout.items():
        absolute_layout[element] = {
            "x": int(rel["x"] * screen_width),
            "y": int(rel["y"] * screen_height),
            "width": int(rel["width"] * screen_width),
            "height": int(rel["height"] * screen_height),
        }
    return absolute_layout