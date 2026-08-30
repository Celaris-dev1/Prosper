"""Genre-aware HUD layout generation."""
from typing import Dict
from .genres import SUPPORTED_GENRES

HUD_LAYOUTS: Dict[str, Dict] = {
    "fantasy": {
        "health_bar": {"x": 20, "y": 20, "width": 300, "height": 30},
        "mana_bar": {"x": 20, "y": 60, "width": 300, "height": 20},
        "minimap": {"x": 1600, "y": 20, "width": 200, "height": 200},
        "chat": {"x": 20, "y": 800, "width": 600, "height": 200},
        "inventory": {"x": 1400, "y": 600, "width": 300, "height": 300},
    },
    "sci-fi": {
        "health_bar": {"x": 20, "y": 20, "width": 250, "height": 25},
        "shield_bar": {"x": 20, "y": 55, "width": 250, "height": 15},
        "minimap": {"x": 1650, "y": 20, "width": 180, "height": 180},
        "chat": {"x": 20, "y": 850, "width": 500, "height": 150},
        "inventory": {"x": 1450, "y": 650, "width": 280, "height": 250},
    },
    "horror": {
        "health_bar": {"x": 20, "y": 20, "width": 200, "height": 20},
        "sanity_bar": {"x": 20, "y": 50, "width": 200, "height": 15},
        "minimap": {"x": 1700, "y": 20, "width": 150, "height": 150},
        "chat": {"x": 20, "y": 880, "width": 400, "height": 120},
        "inventory": {"x": 1500, "y": 700, "width": 250, "height": 200},
    },
    "cyberpunk": {
        "health_bar": {"x": 20, "y": 20, "width": 300, "height": 25},
        "energy_bar": {"x": 20, "y": 55, "width": 300, "height": 15},
        "minimap": {"x": 1600, "y": 20, "width": 200, "height": 200},
        "chat": {"x": 20, "y": 820, "width": 600, "height": 180},
        "inventory": {"x": 1400, "y": 600, "width": 320, "height": 300},
    },
    "steampunk": {
        "health_bar": {"x": 20, "y": 20, "width": 280, "height": 30},
        "steam_bar": {"x": 20, "y": 60, "width": 280, "height": 20},
        "minimap": {"x": 1620, "y": 20, "width": 180, "height": 180},
        "chat": {"x": 20, "y": 840, "width": 550, "height": 160},
        "inventory": {"x": 1420, "y": 650, "width": 300, "height": 250},
    },
    "post-apocalyptic": {
        "health_bar": {"x": 20, "y": 20, "width": 250, "height": 25},
        "radiation_bar": {"x": 20, "y": 55, "width": 250, "height": 15},
        "minimap": {"x": 1650, "y": 20, "width": 170, "height": 170},
        "chat": {"x": 20, "y": 860, "width": 500, "height": 140},
        "inventory": {"x": 1450, "y": 680, "width": 280, "height": 220},
    },
}


def get_hud_layout(genre: str) -> Dict:
    """Return the HUD layout for a given genre."""
    if genre not in SUPPORTED_GENRES:
        raise ValueError(f"Unsupported genre: {genre}. Supported: {sorted(SUPPORTED_GENRES)}")
    return HUD_LAYOUTS[genre]