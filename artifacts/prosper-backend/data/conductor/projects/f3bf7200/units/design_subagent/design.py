"""
Neon Platformer v2 – Design Specification
-----------------------------------------
Centralized design constants for palette, HUD layout, typography,
and AI asset generation prompts. Consumed by all rendering and UI systems.
"""

from typing import Dict, List, Any

DESIGN: Dict[str, Any] = {
    "palette": {
        "background": {
            "deep_space": "#0a0a1a",
            "midnight": "#141428",
            "nebula": "#1a1a3a",
        },
        "primary": {
            "neon_cyan": "#00f0ff",
            "neon_magenta": "#ff00ff",
            "neon_yellow": "#ffff00",
        },
        "secondary": {
            "electric_blue": "#0077ff",
            "hot_pink": "#ff1493",
            "lime_green": "#39ff14",
        },
        "ui": {
            "text_light": "#ffffff",
            "text_dark": "#0a0a1a",
            "panel_bg": "rgba(0,0,0,0.7)",
            "panel_border": "#00f0ff",
        },
        "danger": "#ff4444",
        "success": "#39ff14",
    },
    "hud_layout": {
        "top_bar": {
            "height": 50,
            "background": "rgba(0,0,0,0.6)",
            "border_bottom": "2px solid #00f0ff",
            "items": ["score", "lives", "gem_count", "timer"],
        },
        "score": {
            "position": "left",
            "font_size": 24,
            "font_color": "#ffffff",
            "prefix": "SCORE: ",
        },
        "lives": {
            "position": "center-left",
            "font_size": 20,
            "icon": "♥",
            "color": "#ff4444",
        },
        "gem_count": {
            "position": "center",
            "font_size": 20,
            "icon": "◆",
            "color": "#ff00ff",
        },
        "timer": {
            "position": "right",
            "font_size": 20,
            "color": "#00f0ff",
        },
        "menu": {
            "title_font_size": 64,
            "subtitle_font_size": 24,
            "button_font_size": 28,
            "button_bg": "#00f0ff",
            "button_text": "#0a0a1a",
            "button_hover_bg": "#ff00ff",
        },
        "game_over": {
            "title": "GAME OVER",
            "title_color": "#ff4444",
            "background": "rgba(0,0,0,0.85)",
            "score_font_size": 32,
            "message_font_size": 20,
        },
    },
    "typography": {
        "font_family": "'Orbitron', 'Arial Black', sans-serif",
        "headings": {
            "font_weight": 700,
            "letter_spacing": "2px",
            "text_shadow": "0 0 10px #00f0ff",
        },
        "body": {
            "font_weight": 400,
            "letter_spacing": "1px",
        },
        "sizes": {
            "h1": 64,
            "h2": 48,
            "h3": 32,
            "body": 18,
            "small": 14,
        },
    },
    "asset_prompts": {
        "player": "16-bit retro platformer hero, neon cyan and magenta accents, side view, running pose, transparent background",
        "enemy": "hostile robot enemy, glowing red eyes, neon magenta highlights, side view, menacing pose, transparent background",
        "gem": "glowing neon magenta diamond gem, star sparkle, 16-bit style, transparent background",
        "tile": "neon cyan platform tile, dark space background, glowing edges, 16-bit texture, seamless tile",
        "background_far": "parallax starfield, deep blue nebula, distant stars, dark space background",
        "background_mid": "silhouette of futuristic city skyline, neon cyan and magenta lights, dark purple sky",
        "background_near": "futuristic neon palm trees and rocks, glowing outlines, dark background",
        "flag": "checkered flag, neon yellow and black, waving, 16-bit style, transparent background",
    },
}

def get_design() -> Dict[str, Any]:
    """Return the full design specification."""
    return DESIGN

def get_color(key: str) -> str:
    """Retrieve a color by dot path (e.g., 'palette.primary.neon_cyan')."""
    parts = key.split('.')
    node: Any = DESIGN
    for part in parts:
        node = node[part]
    if not isinstance(node, str):
        raise ValueError(f"Expected color string at '{key}', got {type(node)}")
    return node

def get_asset_prompts() -> List[str]:
    """Return list of asset generation prompts."""
    return list(DESIGN["asset_prompts"].values())

# Example usage:
# design = get_design()
# print(design["palette"]["primary"]["neon_cyan"])
# prompt_list = get_asset_prompts()