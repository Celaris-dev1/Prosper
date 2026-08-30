"""
Design Subagent Service
Provides genre-aware design specifications for the multiplayer Phaser game.
Consumed by all downstream systems (rendering, UI, asset generation).
"""

from typing import Dict, Any, List

# ---------------------------------------------------------------------------
# Version
# ---------------------------------------------------------------------------
DESIGN_SPEC_VERSION = "1.0.0"

# ---------------------------------------------------------------------------
# Genre-aware color palette (sci-fi / neon theme)
# ---------------------------------------------------------------------------
COLOR_PALETTE: Dict[str, str] = {
    "background": "#0a0a1a",
    "primary": "#00e5ff",
    "secondary": "#ff00e5",
    "accent": "#ffd700",
    "success": "#00ff88",
    "danger": "#ff4444",
    "neutral": "#8888aa",
    "text": "#ffffff",
    "text_dim": "#a0a0c0",
    "panel": "#1a1a2e",
    "panel_border": "#3a3a5e",
}

# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------
TYPOGRAPHY: Dict[str, Dict[str, Any]] = {
    "font_family": "Orbitron, sans-serif",
    "sizes": {
        "h1": 48,
        "h2": 36,
        "h3": 24,
        "body": 18,
        "small": 14,
        "tiny": 12,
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

# ---------------------------------------------------------------------------
# HUD layout (screen-relative coordinates, 0..1)
# ---------------------------------------------------------------------------
HUD_LAYOUT: Dict[str, Dict[str, Any]] = {
    "score": {
        "x": 0.02,
        "y": 0.02,
        "align": "left",
        "font_size": "h2",
    },
    "health": {
        "x": 0.98,
        "y": 0.02,
        "align": "right",
        "font_size": "h2",
    },
    "ammo": {
        "x": 0.5,
        "y": 0.98,
        "align": "center",
        "font_size": "body",
    },
    "minimap": {
        "x": 0.98,
        "y": 0.98,
        "align": "right",
        "size": 0.15,
    },
    "message_log": {
        "x": 0.02,
        "y": 0.5,
        "align": "left",
        "max_lines": 5,
        "font_size": "small",
    },
}

# ---------------------------------------------------------------------------
# Asset prompts (for procedural generation or artist briefs)
# ---------------------------------------------------------------------------
ASSET_PROMPTS: Dict[str, str] = {
    "player_ship": "A sleek neon-blue spaceship, top-down view, glowing cyan accents, dark background, 64x64 pixels.",
    "enemy_ship": "A menacing red and purple alien fighter, top-down view, glowing magenta accents, 64x64 pixels.",
    "bullet": "A small glowing cyan projectile, elongated shape, 8x16 pixels.",
    "powerup": "A golden glowing orb with a lightning bolt icon, 32x32 pixels.",
    "background_stars": "A dark space background with scattered white and blue stars, seamless tile, 512x512 pixels.",
    "explosion": "A sequence of 8 frames showing a fiery orange and yellow explosion, 128x128 pixels.",
    "hud_panel": "A semi-transparent dark blue panel with cyan border, 256x64 pixels.",
    "font": "Orbitron font family, bold, for HUD and UI text.",
}

# ---------------------------------------------------------------------------
# Full design spec
# ---------------------------------------------------------------------------
def get_design_spec() -> Dict[str, Any]:
    """
    Returns the complete design specification as a dictionary.
    """
    return {
        "version": DESIGN_SPEC_VERSION,
        "palette": COLOR_PALETTE,
        "typography": TYPOGRAPHY,
        "hud_layout": HUD_LAYOUT,
        "asset_prompts": ASSET_PROMPTS,
    }

# ---------------------------------------------------------------------------
# Validation (called at import time to catch errors early)
# ---------------------------------------------------------------------------
def _validate_spec() -> None:
    spec = get_design_spec()
    assert spec["version"], "Version missing"
    assert isinstance(spec["palette"], dict) and len(spec["palette"]) > 0, "Palette invalid"
    for color in spec["palette"].values():
        assert color.startswith("#") and len(color) == 7, f"Invalid color: {color}"
    assert isinstance(spec["typography"], dict) and "sizes" in spec["typography"], "Typography invalid"
    assert isinstance(spec["hud_layout"], dict) and len(spec["hud_layout"]) > 0, "HUD layout invalid"
    assert isinstance(spec["asset_prompts"], dict) and len(spec["asset_prompts"]) > 0, "Asset prompts invalid"

_validate_spec()