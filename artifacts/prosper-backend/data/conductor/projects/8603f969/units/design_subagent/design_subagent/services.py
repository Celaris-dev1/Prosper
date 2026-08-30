from typing import Dict, List
from .models import DesignSpec, ColorPalette, HUDLayout, Typography, AssetPrompt

_DESIGNS: Dict[str, DesignSpec] = {
    "fruit_catch": DesignSpec(
        genre="fruit_catch",
        palette=ColorPalette(
            primary="#4CAF50",
            secondary="#FF9800",
            accent="#FFEB3B",
            background="#87CEEB",
            text="#FFFFFF",
            fruit_colors=["#FF0000", "#FFA500", "#FFFF00", "#00FF00", "#800080"],
            bomb_color="#333333",
            basket_color="#8B4513",
        ),
        hud=HUDLayout(),
        typography=Typography(),
        asset_prompts=AssetPrompt(
            fruit="Cartoonish colorful fruits (apple, orange, banana, grape) with simple shapes and bright colors, transparent background",
            bomb="Cartoonish black bomb with a lit fuse, simple shape, transparent background",
            basket="Cartoonish woven basket, brown, open top, simple shape, transparent background",
            background="Bright blue sky with fluffy white clouds, cartoon style, no text",
        ),
    ),
    "arcade": DesignSpec(
        genre="arcade",
        palette=ColorPalette(
            primary="#FF5722",
            secondary="#2196F3",
            accent="#FFC107",
            background="#1E1E1E",
            text="#FFFFFF",
            fruit_colors=["#FF0000", "#FFA500", "#FFFF00", "#00FF00", "#800080"],
            bomb_color="#000000",
            basket_color="#795548",
        ),
        hud=HUDLayout(),
        typography=Typography(font_family="'Press Start 2P', cursive"),
        asset_prompts=AssetPrompt(
            fruit="Pixel art fruits, 8-bit style, bright colors, transparent background",
            bomb="Pixel art bomb, 8-bit style, black with fuse, transparent background",
            basket="Pixel art basket, 8-bit style, brown, transparent background",
            background="Dark space background with stars, pixel art style",
        ),
    ),
}

def generate_design_spec(genre: str) -> DesignSpec:
    """Return the design spec for the given genre, or a default if not found."""
    genre = genre.lower().strip()
    return _DESIGNS.get(genre, _DESIGNS["arcade"])

def list_genres() -> List[str]:
    return list(_DESIGNS.keys())