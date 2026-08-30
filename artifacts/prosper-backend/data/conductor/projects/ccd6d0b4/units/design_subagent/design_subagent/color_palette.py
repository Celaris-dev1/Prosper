"""Color palette generation for Nebula Drift."""

from typing import Dict, List

# Predefined palettes for different themes
_PALETTES = {
    "neon": {
        "background": "#0a0a1a",
        "primary": "#00f0ff",
        "secondary": "#ff00ff",
        "accent": "#ffff00",
        "danger": "#ff4444",
        "success": "#44ff44",
        "text": "#ffffff",
        "text_dim": "#8888aa",
    },
    "retro": {
        "background": "#101018",
        "primary": "#ff6600",
        "secondary": "#00ccff",
        "accent": "#ffcc00",
        "danger": "#ff0000",
        "success": "#00ff00",
        "text": "#f0f0f0",
        "text_dim": "#808080",
    },
    "dark": {
        "background": "#050508",
        "primary": "#00aaff",
        "secondary": "#aa00ff",
        "accent": "#ffaa00",
        "danger": "#ff3333",
        "success": "#33ff33",
        "text": "#e0e0e0",
        "text_dim": "#666666",
    },
}

def list_palette_themes() -> List[str]:
    """Return available palette theme names."""
    return list(_PALETTES.keys())

def get_color_palette(theme: str = "neon") -> Dict[str, str]:
    """Return a color palette for the given theme.

    Args:
        theme: One of the available themes (see list_palette_themes).

    Returns:
        A dictionary mapping color roles to hex strings.

    Raises:
        ValueError: If the theme is not recognized.
    """
    if theme not in _PALETTES:
        raise ValueError(f"Unknown theme '{theme}'. Available: {list_palette_themes()}")
    # Return a copy to prevent external mutation
    return dict(_PALETTES[theme])