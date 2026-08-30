"""
Design specifications for Sky Colony Defense.

Defines the color palette, HUD layout, and typography used across the game.
All values are static and intended to be consumed by other systems.
"""

from typing import Dict, Any


# Color palette (hex strings) for the sky-colony theme.
PALETTE: Dict[str, str] = {
    "background": "#87CEEB",          # sky blue
    "sky_gradient_top": "#4A90D9",    # deeper blue for gradient top
    "sky_gradient_bottom": "#87CEEB", # lighter blue for gradient bottom
    "island": "#8B7355",              # earthy brown for island rock
    "island_grass": "#4CAF50",        # green for island grass
    "tower_base": "#B0C4DE",          # light steel blue for tower bases
    "tower_metal": "#708090",         # slate gray for metal parts
    "tower_energy": "#00FFFF",        # cyan for energy cores
    "raider": "#FF4500",              # orange-red for raider enemies
    "wyvern": "#32CD32",              # lime green for wyvern enemies
    "boss": "#8A2BE2",                # blue-violet for the siege boss
    "projectile": "#FFD700",          # gold for projectiles
    "ui_background": "#2F4F4F",       # dark slate for UI panels
    "ui_foreground": "#FFFFFF",       # white for UI text/icons
    "ui_accent": "#FFD700",           # gold for UI highlights
    "health_bar": "#FF0000",          # red for health bars
    "currency": "#FFD700",            # gold for currency display
    "wave_text": "#FFFFFF",           # white for wave counter
}

# HUD layout using relative coordinates (0.0 to 1.0) for screen placement.
HUD_LAYOUT: Dict[str, Dict[str, float]] = {
    "health_bar": {"x": 0.02, "y": 0.02, "width": 0.2, "height": 0.03},
    "wave_counter": {"x": 0.5, "y": 0.02, "width": 0.1, "height": 0.03},
    "currency": {"x": 0.8, "y": 0.02, "width": 0.1, "height": 0.03},
    "tower_menu": {"x": 0.02, "y": 0.8, "width": 0.2, "height": 0.15},
    "build_button": {"x": 0.25, "y": 0.8, "width": 0.1, "height": 0.05},
    "upgrade_button": {"x": 0.25, "y": 0.86, "width": 0.1, "height": 0.05},
    "sell_button": {"x": 0.25, "y": 0.92, "width": 0.1, "height": 0.05},
    "speed_button": {"x": 0.9, "y": 0.9, "width": 0.08, "height": 0.05},
}

# Typography settings for UI text.
TYPOGRAPHY: Dict[str, Any] = {
    "font_family": "Roboto",
    "title_size": 36,
    "subtitle_size": 24,
    "body_size": 16,
    "small_size": 12,
    "weight_bold": 700,
    "weight_normal": 400,
}


class DesignSpec:
    """
    Aggregates all design specifications into a single object.
    """

    def __init__(self) -> None:
        self.palette = PALETTE
        self.hud_layout = HUD_LAYOUT
        self.typography = TYPOGRAPHY

    def to_dict(self) -> Dict[str, Any]:
        """Return the full design spec as a dictionary."""
        return {
            "palette": self.palette,
            "hud_layout": self.hud_layout,
            "typography": self.typography,
        }

    def validate(self) -> bool:
        """
        Validate that all required keys are present and non-empty.
        Returns True if valid, raises ValueError otherwise.
        """
        required_palette_keys = [
            "background", "sky_gradient_top", "sky_gradient_bottom",
            "island", "island_grass", "tower_base", "tower_metal",
            "tower_energy", "raider", "wyvern", "boss", "projectile",
            "ui_background", "ui_foreground", "ui_accent",
            "health_bar", "currency", "wave_text"
        ]
        for key in required_palette_keys:
            if key not in self.palette or not self.palette[key]:
                raise ValueError(f"Missing or empty palette key: {key}")

        required_hud_keys = [
            "health_bar", "wave_counter", "currency", "tower_menu",
            "build_button", "upgrade_button", "sell_button", "speed_button"
        ]
        for key in required_hud_keys:
            if key not in self.hud_layout:
                raise ValueError(f"Missing HUD layout key: {key}")
            item = self.hud_layout[key]
            for coord in ("x", "y", "width", "height"):
                if coord not in item or not isinstance(item[coord], (int, float)):
                    raise ValueError(f"Invalid HUD layout for {key}: missing {coord}")

        required_typography_keys = [
            "font_family", "title_size", "subtitle_size",
            "body_size", "small_size", "weight_bold", "weight_normal"
        ]
        for key in required_typography_keys:
            if key not in self.typography or not self.typography[key]:
                raise ValueError(f"Missing or empty typography key: {key}")

        return True