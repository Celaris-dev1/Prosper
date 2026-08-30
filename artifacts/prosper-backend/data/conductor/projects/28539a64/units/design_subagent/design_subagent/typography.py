"""
Typography definitions for the game HUD and UI.
"""

from typing import Dict, Any

# Base typography
BASE_TYPOGRAPHY = {
    "font_family_heading": "'Orbitron', sans-serif",
    "font_family_body": "'Roboto', sans-serif",
    "font_family_mono": "'Courier New', monospace",
    "sizes": {
        "hud_title": 24,
        "hud_subtitle": 18,
        "hud_body": 14,
        "hud_small": 12,
        "menu_title": 32,
        "menu_button": 20,
        "chat": 14,
        "damage_numbers": 16,
    },
    "weights": {
        "normal": 400,
        "bold": 700,
    },
    "line_heights": {
        "tight": 1.2,
        "normal": 1.5,
        "loose": 1.8,
    },
}

# Genre-specific adjustments
GENRE_TYPOGRAPHY = {
    "cyberpunk": {
        "font_family_heading": "'Orbitron', sans-serif",
        "font_family_body": "'Rajdhani', sans-serif",
        "font_family_mono": "'Share Tech Mono', monospace",
    },
    "fantasy": {
        "font_family_heading": "'Cinzel', serif",
        "font_family_body": "'Lora', serif",
        "font_family_mono": "'Courier New', monospace",
    },
    "sci-fi": {
        "font_family_heading": "'Exo 2', sans-serif",
        "font_family_body": "'Titillium Web', sans-serif",
        "font_family_mono": "'Space Mono', monospace",
    },
    "post-apocalyptic": {
        "font_family_heading": "'Rye', cursive",
        "font_family_body": "'Special Elite', cursive",
        "font_family_mono": "'Courier New', monospace",
    },
}

def get_typography(genre: str = "cyberpunk") -> Dict[str, Any]:
    """
    Return typography settings for the given genre.
    Merges base with genre-specific overrides.
    """
    genre = genre.lower()
    typography = BASE_TYPOGRAPHY.copy()
    if genre in GENRE_TYPOGRAPHY:
        typography.update(GENRE_TYPOGRAPHY[genre])
    return typography