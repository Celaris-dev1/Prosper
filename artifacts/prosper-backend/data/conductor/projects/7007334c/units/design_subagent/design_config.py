"""
Design Subagent for Neon Platformer.

Provides genre-aware color palette, HUD layout, typography, and asset prompts.
Consumed by downstream systems (renderer, UI, asset pipeline).
"""

from typing import Dict, List, Any

# ---------------------------------------------------------------------------
# Color Palette (Neon / Synthwave)
# ---------------------------------------------------------------------------
COLOR_PALETTE: Dict[str, str] = {
    "background": "#0f0f23",       # deep space blue
    "background_alt": "#1a1a3e",   # darker purple for parallax layers
    "player": "#00ffcc",           # neon cyan
    "player_glow": "#00ffaa",
    "enemy": "#ff0066",            # neon magenta
    "enemy_glow": "#ff3388",
    "gem": "#ffcc00",              # neon yellow
    "gem_glow": "#ffee66",
    "flag": "#ffffff",             # white for contrast
    "flag_pole": "#00ccff",
    "ground": "#2d2d5e",           # dark indigo
    "ground_highlight": "#4d4d8f",
    "hud_text": "#ffffff",
    "hud_background": "rgba(0,0,0,0.5)",
    "hud_border": "#00ffcc",
}

# ---------------------------------------------------------------------------
# HUD Layout (screen-space proportions)
# ---------------------------------------------------------------------------
HUD_LAYOUT: Dict[str, Dict[str, Any]] = {
    "score": {
        "x": 0.02,          # 2% from left
        "y": 0.02,          # 2% from top
        "font_size": 24,
        "color": COLOR_PALETTE["hud_text"],
        "background": COLOR_PALETTE["hud_background"],
        "border": COLOR_PALETTE["hud_border"],
        "padding": 8,
    },
    "lives": {
        "x": 0.02,
        "y": 0.08,
        "font_size": 20,
        "color": COLOR_PALETTE["hud_text"],
        "background": COLOR_PALETTE["hud_background"],
        "border": COLOR_PALETTE["hud_border"],
        "padding": 8,
    },
    "timer": {
        "x": 0.98,
        "y": 0.02,
        "anchor": "top-right",
        "font_size": 24,
        "color": COLOR_PALETTE["hud_text"],
        "background": COLOR_PALETTE["hud_background"],
        "border": COLOR_PALETTE["hud_border"],
        "padding": 8,
    },
}

# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------
TYPOGRAPHY: Dict[str, Dict[str, Any]] = {
    "font_family": "Orbitron, sans-serif",  # futuristic, rounded
    "sizes": {
        "title": 48,
        "hud": 24,
        "body": 18,
        "small": 14,
    },
    "weights": {
        "normal": 400,
        "bold": 700,
    },
    "letter_spacing": 1.5,  # px
}

# ---------------------------------------------------------------------------
# Asset Prompts (for procedural generation or AI art)
# ---------------------------------------------------------------------------
ASSET_PROMPTS: Dict[str, List[str]] = {
    "player": [
        "neon cyan pixel art character, running animation, side view, 16x16",
        "synthwave style, glowing outlines, dark background",
    ],
    "enemy": [
        "neon magenta pixel art enemy, spiky, side view, 16x16",
        "menacing, glowing eyes, dark outline",
    ],
    "gem": [
        "neon yellow pixel art gem, diamond shape, glowing, 8x8",
        "sparkling, high contrast",
    ],
    "flag": [
        "white flag on neon blue pole, pixel art, 16x32",
        "waving, synthwave background",
    ],
    "background_layer_1": [
        "dark purple pixel art mountains, distant, parallax",
        "synthwave grid, sunset, neon accents",
    ],
    "background_layer_2": [
        "dark blue pixel art city skyline, mid-distance, parallax",
        "neon lights, cyberpunk vibe",
    ],
    "ground": [
        "dark indigo pixel art platform, top surface highlighted",
        "neon cyan edge glow, synthwave grid texture",
    ],
}

# ---------------------------------------------------------------------------
# Public getters (for downstream convenience)
# ---------------------------------------------------------------------------
def get_color_palette() -> Dict[str, str]:
    """Return the full color palette."""
    return COLOR_PALETTE.copy()

def get_hud_layout() -> Dict[str, Dict[str, Any]]:
    """Return the HUD layout configuration."""
    return HUD_LAYOUT.copy()

def get_typography() -> Dict[str, Dict[str, Any]]:
    """Return the typography configuration."""
    return TYPOGRAPHY.copy()

def get_asset_prompts() -> Dict[str, List[str]]:
    """Return the asset prompts for each asset type."""
    return ASSET_PROMPTS.copy()

# ---------------------------------------------------------------------------
# Usage example (commented out)
# ---------------------------------------------------------------------------
# from design_config import get_color_palette, get_hud_layout
# palette = get_color_palette()
# hud = get_hud_layout()
# print(palette["player"])  # "#00ffcc"
# print(hud["score"]["font_size"])  # 24