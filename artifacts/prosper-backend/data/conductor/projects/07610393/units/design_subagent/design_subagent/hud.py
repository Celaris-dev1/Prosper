"""HUD layout templates per genre."""

from typing import Dict, Any

# HUD layout definitions: positions and components.
# Coordinates are relative (0.0-1.0) to screen dimensions.
HUD_LAYOUTS: Dict[str, Dict[str, Any]] = {
    "fantasy": {
        "health_bar": {"position": (0.05, 0.05), "size": (0.2, 0.03)},
        "mana_bar": {"position": (0.05, 0.09), "size": (0.2, 0.03)},
        "minimap": {"position": (0.85, 0.05), "size": (0.12, 0.12)},
        "inventory": {"position": (0.05, 0.85), "size": (0.3, 0.1)},
        "quest_log": {"position": (0.7, 0.85), "size": (0.25, 0.1)},
    },
    "sci-fi": {
        "health_bar": {"position": (0.02, 0.02), "size": (0.15, 0.02)},
        "shield_bar": {"position": (0.02, 0.05), "size": (0.15, 0.02)},
        "minimap": {"position": (0.9, 0.02), "size": (0.08, 0.08)},
        "ammo": {"position": (0.85, 0.9), "size": (0.1, 0.05)},
        "objective": {"position": (0.5, 0.02), "size": (0.3, 0.05)},
    },
    "horror": {
        "health_bar": {"position": (0.05, 0.05), "size": (0.2, 0.02)},
        "stamina_bar": {"position": (0.05, 0.08), "size": (0.2, 0.02)},
        "flashlight": {"position": (0.9, 0.9), "size": (0.08, 0.08)},
        "inventory": {"position": (0.05, 0.85), "size": (0.3, 0.1)},
        "note": {"position": (0.7, 0.85), "size": (0.25, 0.1)},
    },
    "cyberpunk": {
        "health_bar": {"position": (0.02, 0.02), "size": (0.12, 0.02)},
        "cyberdeck": {"position": (0.02, 0.05), "size": (0.12, 0.02)},
        "minimap": {"position": (0.9, 0.02), "size": (0.08, 0.08)},
        "ammo": {"position": (0.85, 0.9), "size": (0.1, 0.05)},
        "hack_log": {"position": (0.7, 0.85), "size": (0.25, 0.1)},
    },
    "steampunk": {
        "health_bar": {"position": (0.05, 0.05), "size": (0.2, 0.03)},
        "steam_gauge": {"position": (0.05, 0.09), "size": (0.2, 0.03)},
        "minimap": {"position": (0.85, 0.05), "size": (0.12, 0.12)},
        "inventory": {"position": (0.05, 0.85), "size": (0.3, 0.1)},
        "quest_log": {"position": (0.7, 0.85), "size": (0.25, 0.1)},
    },
    "postapocalyptic": {
        "health_bar": {"position": (0.05, 0.05), "size": (0.2, 0.03)},
        "radiation": {"position": (0.05, 0.09), "size": (0.2, 0.03)},
        "minimap": {"position": (0.85, 0.05), "size": (0.12, 0.12)},
        "inventory": {"position": (0.05, 0.85), "size": (0.3, 0.1)},
        "quest_log": {"position": (0.7, 0.85), "size": (0.25, 0.1)},
    },
}

DEFAULT_GENRE = "fantasy"


def get_hud_layout(genre: str) -> Dict[str, Any]:
    """
    Return HUD layout for a given genre.

    Args:
        genre: The genre name (case-insensitive).

    Returns:
        A dictionary of HUD components with positions and sizes.

    Raises:
        ValueError: If the genre is not supported.
    """
    if not isinstance(genre, str):
        raise TypeError("genre must be a string")
    genre_key = genre.strip().lower()
    if genre_key not in HUD_LAYOUTS:
        raise ValueError(f"Unsupported genre: {genre}. Supported genres: {', '.join(HUD_LAYOUTS.keys())}")
    return HUD_LAYOUTS[genre_key].copy()