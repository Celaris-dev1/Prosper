"""
Typography and HUD layout specifications.
"""

# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------

_TYPOGRAPHY = {
    "fantasy": {
        "font_family": {
            "heading": "Cinzel, serif",
            "body": "Lora, serif",
            "ui": "Open Sans, sans-serif",
        },
        "sizes": {
            "h1": 48,
            "h2": 36,
            "h3": 28,
            "body": 18,
            "small": 14,
        },
        "weights": {
            "heading": 700,
            "body": 400,
            "ui": 600,
        },
    },
    "sci-fi": {
        "font_family": {
            "heading": "Orbitron, sans-serif",
            "body": "Roboto, sans-serif",
            "ui": "Exo, sans-serif",
        },
        "sizes": {
            "h1": 44,
            "h2": 32,
            "h3": 24,
            "body": 16,
            "small": 12,
        },
        "weights": {
            "heading": 700,
            "body": 400,
            "ui": 500,
        },
    },
    "cyberpunk": {
        "font_family": {
            "heading": "Audiowide, sans-serif",
            "body": "Rajdhani, sans-serif",
            "ui": "Share Tech Mono, monospace",
        },
        "sizes": {
            "h1": 52,
            "h2": 40,
            "h3": 30,
            "body": 18,
            "small": 14,
        },
        "weights": {
            "heading": 700,
            "body": 500,
            "ui": 400,
        },
    },
    "post-apocalyptic": {
        "font_family": {
            "heading": "Rye, serif",
            "body": "Special Elite, monospace",
            "ui": "Courier Prime, monospace",
        },
        "sizes": {
            "h1": 46,
            "h2": 34,
            "h3": 26,
            "body": 17,
            "small": 13,
        },
        "weights": {
            "heading": 700,
            "body": 400,
            "ui": 400,
        },
    },
}


def get_typography(genre: str) -> dict:
    """
    Returns typography spec for the given genre.

    Args:
        genre: One of the supported genres.

    Returns:
        dict with keys: font_family, sizes, weights.
    """
    genre = genre.lower()
    if genre not in _TYPOGRAPHY:
        raise ValueError(f"Unsupported genre '{genre}'. Must be one of {sorted(_TYPOGRAPHY.keys())}")
    return _TYPOGRAPHY[genre]


# ---------------------------------------------------------------------------
# HUD Layout
# ---------------------------------------------------------------------------

# Normalized coordinates (0.0 to 1.0) relative to screen dimensions.
_HUD_LAYOUTS = {
    "fantasy": {
        "health_bar": {"x": 0.05, "y": 0.05, "w": 0.25, "h": 0.03},
        "mana_bar": {"x": 0.05, "y": 0.09, "w": 0.25, "h": 0.03},
        "minimap": {"x": 0.85, "y": 0.05, "w": 0.12, "h": 0.15},
        "score": {"x": 0.5, "y": 0.05, "w": 0.1, "h": 0.04},
        "chat": {"x": 0.05, "y": 0.85, "w": 0.3, "h": 0.1},
        "inventory": {"x": 0.7, "y": 0.8, "w": 0.25, "h": 0.15},
    },
    "sci-fi": {
        "health_bar": {"x": 0.02, "y": 0.02, "w": 0.2, "h": 0.02},
        "mana_bar": {"x": 0.02, "y": 0.05, "w": 0.2, "h": 0.02},
        "minimap": {"x": 0.88, "y": 0.02, "w": 0.1, "h": 0.12},
        "score": {"x": 0.5, "y": 0.02, "w": 0.08, "h": 0.03},
        "chat": {"x": 0.02, "y": 0.88, "w": 0.25, "h": 0.08},
        "inventory": {"x": 0.75, "y": 0.85, "w": 0.2, "h": 0.12},
    },
    "cyberpunk": {
        "health_bar": {"x": 0.03, "y": 0.03, "w": 0.22, "h": 0.025},
        "mana_bar": {"x": 0.03, "y": 0.065, "w": 0.22, "h": 0.025},
        "minimap": {"x": 0.87, "y": 0.03, "w": 0.1, "h": 0.13},
        "score": {"x": 0.5, "y": 0.03, "w": 0.09, "h": 0.035},
        "chat": {"x": 0.03, "y": 0.87, "w": 0.28, "h": 0.09},
        "inventory": {"x": 0.72, "y": 0.82, "w": 0.22, "h": 0.14},
    },
    "post-apocalyptic": {
        "health_bar": {"x": 0.04, "y": 0.04, "w": 0.24, "h": 0.03},
        "mana_bar": {"x": 0.04, "y": 0.08, "w": 0.24, "h": 0.03},
        "minimap": {"x": 0.86, "y": 0.04, "w": 0.11, "h": 0.14},
        "score": {"x": 0.5, "y": 0.04, "w": 0.1, "h": 0.04},
        "chat": {"x": 0.04, "y": 0.86, "w": 0.3, "h": 0.1},
        "inventory": {"x": 0.7, "y": 0.8, "w": 0.24, "h": 0.16},
    },
}


def get_hud_layout(genre: str) -> dict:
    """
    Returns HUD layout spec for the given genre.

    Args:
        genre: One of the supported genres.

    Returns:
        dict with keys: health_bar, mana_bar, minimap, score, chat, inventory.
        Each value is a dict with normalized x, y, w, h.
    """
    genre = genre.lower()
    if genre not in _HUD_LAYOUTS:
        raise ValueError(f"Unsupported genre '{genre}'. Must be one of {sorted(_HUD_LAYOUTS.keys())}")
    return _HUD_LAYOUTS[genre]