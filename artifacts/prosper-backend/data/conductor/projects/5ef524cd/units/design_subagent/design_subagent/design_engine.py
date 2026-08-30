"""
Design engine for the Prosper Conductor's design subagent.

Produces design tokens and asset prompts based on a genre string.
Currently supports only 'space' (the project's primary genre), but
the architecture is extensible.

All functions validate inputs and raise DesignSubagentError for
invalid or unsupported genres.
"""

from typing import Dict, List, Any

# ---------------------------------------------------------------------------
# Constants and validation
# ---------------------------------------------------------------------------

SUPPORTED_GENRES = {"space"}

# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------

class DesignSubagentError(ValueError):
    """Raised when an invalid genre or malformed input is provided."""


def _validate_genre(genre: str) -> str:
    """
    Validate and normalize genre input.

    Args:
        genre: The genre string.

    Returns:
        The normalized genre (lowercase).

    Raises:
        DesignSubagentError: If genre is not a non-empty string or is unsupported.
    """
    if not isinstance(genre, str) or not genre.strip():
        raise DesignSubagentError("Genre must be a non-empty string.")
    genre = genre.strip().lower()
    if genre not in SUPPORTED_GENRES:
        raise DesignSubagentError(f"Unsupported genre: '{genre}'. Supported: {sorted(SUPPORTED_GENRES)}")
    return genre


# ---------------------------------------------------------------------------
# Design data
# ---------------------------------------------------------------------------

# Color palette for the space genre (deep blues, purples, neon accents)
_SPACE_PALETTE = {
    "primary": "#0B1026",      # Deep space blue
    "secondary": "#1E2A5A",    # Dark navy
    "accent": "#00E5FF",       # Cyan neon
    "warning": "#FF6D00",      # Orange
    "danger": "#FF1744",       # Red
    "success": "#00E676",      # Green
    "background": "#05070F",   # Near black
    "foreground": "#E0E6FF",   # Light blue-white
    "muted": "#7A8BB8",        # Muted blue
}

# HUD layout for the space genre
_SPACE_HUD = {
    "top_bar": {
        "height": 48,
        "elements": [
            {"type": "logo", "alignment": "left"},
            {"type": "faction_status", "alignment": "left"},
            {"type": "system_time", "alignment": "right"},
            {"type": "player_stats", "alignment": "right"},
        ],
    },
    "bottom_bar": {
        "height": 32,
        "elements": [
            {"type": "chat_input", "alignment": "stretch"},
            {"type": "ship_controls", "alignment": "right"},
        ],
    },
    "left_panel": {
        "width": 240,
        "elements": [
            {"type": "radar", "size": "small"},
            {"type": "missions", "size": "medium"},
        ],
    },
    "right_panel": {
        "width": 220,
        "elements": [
            {"type": "cargo_inventory", "size": "medium"},
            {"type": "target_info", "size": "small"},
        ],
    },
    "center_overlay": {
        "elements": [
            {"type": "crosshair", "position": "center"},
            {"type": "speed_indicator", "position": "bottom_center"},
        ],
    },
}

# Typography for the space genre
_SPACE_TYPOGRAPHY = {
    "font_family": "Orbitron, Rajdhani, sans-serif",
    "base_size": 16,
    "scale_ratio": 1.25,
    "weights": {
        "regular": 400,
        "medium": 500,
        "bold": 700,
    },
    "headings": {
        "h1": {"size": 32, "weight": 700, "letter_spacing": 2},
        "h2": {"size": 24, "weight": 700, "letter_spacing": 1.5},
        "h3": {"size": 20, "weight": 500, "letter_spacing": 1},
        "body": {"size": 16, "weight": 400, "letter_spacing": 0.5},
        "small": {"size": 12, "weight": 400, "letter_spacing": 0.5},
    },
    "text_transform": "uppercase",
}

# Asset prompt templates for the space genre
_SPACE_ASSET_PROMPTS = [
    "Spaceship concept art, sleek futuristic design, metallic hull, glowing cyan accents, deep space background, high detail, 4k",
    "Space station interior, holographic displays, neon lighting, crew members in flight suits, cinematic, 8k",
    "Planet surface from orbit, ringed planet, distant stars, dramatic lighting, photorealistic, 4k",
    "Faction emblem, minimalist geometric design, blue and cyan color scheme, vector style, transparent background",
    "Space battle scene, laser beams, explosions, ships maneuvering, dynamic composition, concept art, 8k",
]

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_color_palette(genre: str) -> Dict[str, str]:
    """
    Return the color palette for the given genre.

    Args:
        genre: Genre string (e.g., 'space').

    Returns:
        Dictionary of color roles to hex values.

    Raises:
        DesignSubagentError: If genre is invalid or unsupported.
    """
    genre = _validate_genre(genre)
    return _SPACE_PALETTE.copy()


def get_hud_layout(genre: str) -> Dict[str, Any]:
    """
    Return the HUD layout for the given genre.

    Args:
        genre: Genre string.

    Returns:
        Dictionary describing HUD panels, bars, and overlay elements.

    Raises:
        DesignSubagentError: If genre is invalid or unsupported.
    """
    genre = _validate_genre(genre)
    return _SPACE_HUD.copy()


def get_typography(genre: str) -> Dict[str, Any]:
    """
    Return the typography specification for the given genre.

    Args:
        genre: Genre string.

    Returns:
        Dictionary with font family, sizes, weights, and styles.

    Raises:
        DesignSubagentError: If genre is invalid or unsupported.
    """
    genre = _validate_genre(genre)
    return _SPACE_TYPOGRAPHY.copy()


def get_asset_prompts(genre: str) -> List[str]:
    """
    Return a list of asset generation prompts for the given genre.

    Args:
        genre: Genre string.

    Returns:
        List of prompt strings suitable for image generation tools.

    Raises:
        DesignSubagentError: If genre is invalid or unsupported.
    """
    genre = _validate_genre(genre)
    return _SPACE_ASSET_PROMPTS.copy()


# ---------------------------------------------------------------------------
# Usage example (commented)
# ---------------------------------------------------------------------------
# if __name__ == "__main__":
#     palette = get_color_palette("space")
#     hud = get_hud_layout("space")
#     typo = get_typography("space")
#     prompts = get_asset_prompts("space")
#     print(palette["accent"])  # "#00E5FF"