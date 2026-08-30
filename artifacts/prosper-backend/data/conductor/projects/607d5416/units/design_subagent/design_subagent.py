"""
Design Subagent Service for Roguelike Dungeon.

Generates genre-aware design guidelines: color palette, typography,
HUD layout, and asset prompts. Intended to be consumed by downstream
systems (rendering, UI, asset pipeline).
"""

from typing import Dict, Any, List
import json
import re


class DesignSubagent:
    """
    Service that produces design specifications for a given game genre.
    Currently supports 'roguelike_dungeon' with optional theme variations.
    """

    # Default palette for roguelike dungeon (dark, moody, high contrast)
    DEFAULT_PALETTE = {
        "background": "#1a1a2e",
        "primary": "#e94560",
        "secondary": "#0f3460",
        "accent": "#f5c518",
        "text": "#e0e0e0",
        "text_dark": "#a0a0a0",
        "danger": "#ff4d4d",
        "success": "#4caf50",
        "floor": "#3a3a4a",
        "wall": "#2a2a3a",
        "player": "#00e5ff",
        "enemy": "#ff5722",
        "item": "#ffeb3b",
        "gold": "#ffd700",
        "health": "#ff5252",
        "mana": "#448aff",
    }

    # Default typography for roguelike dungeon
    DEFAULT_TYPOGRAPHY = {
        "font_family": "monospace",
        "font_sizes": {
            "h1": 32,
            "h2": 24,
            "h3": 18,
            "body": 14,
            "small": 12,
            "tiny": 10,
        },
        "line_height": 1.5,
        "letter_spacing": 0.5,
        "font_weight": {
            "normal": 400,
            "bold": 700,
        },
    }

    # Default HUD layout (relative positions, percentages)
    DEFAULT_HUD_LAYOUT = {
        "health_bar": {
            "position": "top-left",
            "width": "20%",
            "height": "5%",
            "offset_x": "2%",
            "offset_y": "2%",
        },
        "mana_bar": {
            "position": "top-left",
            "width": "15%",
            "height": "3%",
            "offset_x": "2%",
            "offset_y": "8%",
        },
        "inventory": {
            "position": "bottom-right",
            "width": "25%",
            "height": "20%",
            "offset_x": "2%",
            "offset_y": "2%",
            "grid": {
                "columns": 4,
                "rows": 5,
                "cell_size": 32,
            },
        },
        "message_log": {
            "position": "bottom-left",
            "width": "40%",
            "height": "15%",
            "offset_x": "2%",
            "offset_y": "2%",
            "max_lines": 6,
        },
        "minimap": {
            "position": "top-right",
            "width": "15%",
            "height": "15%",
            "offset_x": "2%",
            "offset_y": "2%",
        },
        "score": {
            "position": "top-center",
            "width": "10%",
            "height": "5%",
            "offset_x": "0",
            "offset_y": "2%",
        },
    }

    # Asset prompt templates for procedural generation
    ASSET_PROMPTS = {
        "tileset": "A 16x16 pixel art tileset for a dark fantasy roguelike dungeon. Include floor, wall, door, stairs, and various environmental props. Color palette: {palette}. Style: gritty, low-light, high contrast.",
        "player": "A 16x16 pixel art sprite for a roguelike hero. Should be recognizable from a top-down perspective. Include idle, walk, attack, and death animations. Palette: {player_color}. Style: detailed but readable.",
        "enemy": "A 16x16 pixel art sprite for a dungeon monster. The enemy should look menacing and distinct. Include idle, attack, and death frames. Palette: {enemy_color}.",
        "item": "A 16x16 pixel art icon for a collectible item (e.g., potion, weapon, gold). Should be clear and readable at small size. Palette: {item_color}.",
        "ui_panel": "A UI panel background for a roguelike HUD. Dark and subtle with decorative borders. Should not distract from the game area. Palette: {background} and {secondary}.",
        "effect": "A 16x16 pixel art effect sprite (e.g., explosion, magic, heal). Should be semi-transparent and animated. Palette: {accent} and {danger}.",
    }

    def __init__(self, genre: str = "roguelike_dungeon", theme: str = "dark"):
        """
        Initialize the design subagent.

        Args:
            genre: Game genre. Only 'roguelike_dungeon' is supported.
            theme: Visual theme. Only 'dark' is supported.

        Raises:
            ValueError: If genre or theme is unsupported.
        """
        self.genre = self._validate_genre(genre)
        self.theme = self._validate_theme(theme)
        self._palette = self.DEFAULT_PALETTE.copy()
        self._typography = self.DEFAULT_TYPOGRAPHY.copy()
        self._hud_layout = self.DEFAULT_HUD_LAYOUT.copy()
        self._asset_prompts = self.ASSET_PROMPTS.copy()

    def _validate_genre(self, genre: str) -> str:
        """Validate genre input."""
        genre_lower = genre.strip().lower()
        if genre_lower != "roguelike_dungeon":
            raise ValueError(f"Unsupported genre: {genre}. Only 'roguelike_dungeon' is supported.")
        return genre_lower

    def _validate_theme(self, theme: str) -> str:
        """Validate theme input."""
        theme_lower = theme.strip().lower()
        if theme_lower != "dark":
            raise ValueError(f"Unsupported theme: {theme}. Only 'dark' is supported.")
        return theme_lower

    def generate_palette(self) -> Dict[str, str]:
        """
        Return the color palette for the game.

        Returns:
            Dictionary mapping color roles to hex values.
        """
        return self._palette

    def generate_typography(self) -> Dict[str, Any]:
        """
        Return typography guidelines.

        Returns:
            Dictionary with font family, sizes, line height, etc.
        """
        return self._typography

    def generate_hud_layout(self) -> Dict[str, Any]:
        """
        Return HUD layout configuration.

        Returns:
            Dictionary with element positions and dimensions.
        """
        return self._hud_layout

    def generate_asset_prompts(self) -> Dict[str, str]:
        """
        Return asset generation prompts, formatted with the current palette.

        Returns:
            Dictionary mapping asset type to prompt template.
        """
        # Format templates with palette colors
        formatted = {}
        palette = self._palette
        for asset_type, template in self._asset_prompts.items():
            formatted[asset_type] = template.format(
                palette=palette["accent"],  # generic accent for overall palette
                player_color=palette["player"],
                enemy_color=palette["enemy"],
                item_color=palette["item"],
                background=palette["background"],
                secondary=palette["secondary"],
                accent=palette["accent"],
                danger=palette["danger"],
            )
        return formatted

    def generate_all(self) -> Dict[str, Any]:
        """
        Generate all design specs in one call.

        Returns:
            Dictionary with keys: 'palette', 'typography', 'hud_layout', 'asset_prompts'.
        """
        return {
            "palette": self.generate_palette(),
            "typography": self.generate_typography(),
            "hud_layout": self.generate_hud_layout(),
            "asset_prompts": self.generate_asset_prompts(),
        }

    def to_json(self) -> str:
        """
        Serialize all design specs to JSON.

        Returns:
            JSON string.
        """
        return json.dumps(self.generate_all(), indent=2)


# Example usage (commented out for production)
if __name__ == "__main__":
    # Instantiate the service
    agent = DesignSubagent()

    # Generate all specs
    specs = agent.generate_all()

    # Print JSON
    print(agent.to_json())