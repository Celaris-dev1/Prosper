"""HUD layout specification for Nebula Drift."""

from typing import Dict, Any

def get_hud_layout() -> Dict[str, Any]:
    """Return the HUD layout as a dictionary.

    The layout defines positions (x, y) as fractions of screen width/height,
    and sizes (w, h) as fractions of screen dimensions.

    Returns:
        A dictionary with sections for health, score, ammo, etc.
    """
    return {
        "health_bar": {
            "position": {"x": 0.02, "y": 0.02},
            "size": {"w": 0.2, "h": 0.03},
            "color_role": "danger",
        },
        "score": {
            "position": {"x": 0.5, "y": 0.02},
            "anchor": "top_center",
            "font_role": "hud_score",
        },
        "ammo": {
            "position": {"x": 0.02, "y": 0.08},
            "size": {"w": 0.15, "h": 0.02},
            "color_role": "primary",
        },
        "boss_health": {
            "position": {"x": 0.25, "y": 0.02},
            "size": {"w": 0.5, "h": 0.02},
            "color_role": "danger",
            "visible": False,
        },
        "message_log": {
            "position": {"x": 0.02, "y": 0.85},
            "size": {"w": 0.3, "h": 0.1},
            "font_role": "hud_message",
        },
        "minimap": {
            "position": {"x": 0.85, "y": 0.02},
            "size": {"w": 0.13, "h": 0.13},
            "border_color_role": "secondary",
        },
    }