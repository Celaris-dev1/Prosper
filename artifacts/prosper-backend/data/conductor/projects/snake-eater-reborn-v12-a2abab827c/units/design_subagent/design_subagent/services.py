"""Service functions for generating design specifications."""

from .models import AssetPrompt, ColorPalette, DesignSpec, HUDLayout, Typography

THEMES = {
    "desert": {
        "palette": ColorPalette(
            primary="#C2B280",
            secondary="#8B7355",
            accent="#FF6B35",
            background="#1A1A2E",
            text="#F5F5DC",
            danger="#FF4C4C",
            success="#4CAF50",
            warning="#FFC107",
        ),
        "hud": HUDLayout(
            score_position="top-left",
            length_position="top-right",
            speed_position="bottom-left",
            minimap_position="bottom-right",
            pause_button_position="top-center",
            layout_style="corners",
        ),
        "typography": Typography(
            font_family="'Courier New', monospace",
            title_size=48,
            body_size=18,
            hud_size=24,
            button_size=20,
            letter_spacing=1.5,
        ),
        "asset_prompt": AssetPrompt(
            prompt="Desert snake game assets, sand dunes, cacti, skulls, vibrant colors, pixel art style",
            negative_prompt="water, snow, forest, neon, low quality, blurry",
            style="pixel art",
            resolution="256x256",
        ),
    },
    "forest": {
        "palette": ColorPalette(
            primary="#228B22",
            secondary="#006400",
            accent="#FFD700",
            background="#0B3D0B",
            text="#F0FFF0",
            danger="#FF4500",
            success="#32CD32",
            warning="#FFA500",
        ),
        "hud": HUDLayout(
            score_position="top-left",
            length_position="top-right",
            speed_position="bottom-left",
            minimap_position="bottom-right",
            pause_button_position="top-center",
            layout_style="corners",
        ),
        "typography": Typography(
            font_family="'Georgia', serif",
            title_size=42,
            body_size=16,
            hud_size=22,
            button_size=18,
            letter_spacing=1.0,
        ),
        "asset_prompt": AssetPrompt(
            prompt="Forest snake game assets, trees, leaves, mushrooms, vibrant colors, cartoon style",
            negative_prompt="desert, snow, city, low quality, blurry",
            style="cartoon",
            resolution="256x256",
        ),
    },
    "ocean": {
        "palette": ColorPalette(
            primary="#1E90FF",
            secondary="#00008B",
            accent="#00FFFF",
            background="#001F3F",
            text="#E0FFFF",
            danger="#FF6347",
            success="#3CB371",
            warning="#FFD700",
        ),
        "hud": HUDLayout(
            score_position="top-left",
            length_position="top-right",
            speed_position="bottom-left",
            minimap_position="bottom-right",
            pause_button_position="top-center",
            layout_style="corners",
        ),
        "typography": Typography(
            font_family="'Arial', sans-serif",
            title_size=44,
            body_size=17,
            hud_size=23,
            button_size=19,
            letter_spacing=1.2,
        ),
        "asset_prompt": AssetPrompt(
            prompt="Ocean snake game assets, waves, fish, coral, bright colors, vector style",
            negative_prompt="desert, forest, low quality, blurry",
            style="vector",
            resolution="256x256",
        ),
    },
}


def get_theme(genre: str) -> dict:
    """Return the theme dictionary for a genre, defaulting to desert."""
    genre = genre.lower().strip()
    return THEMES.get(genre, THEMES["desert"])


def generate_palette(genre: str) -> ColorPalette:
    """Generate a color palette for the given genre."""
    return get_theme(genre)["palette"]


def generate_hud(genre: str) -> HUDLayout:
    """Generate a HUD layout for the given genre."""
    return get_theme(genre)["hud"]


def generate_typography(genre: str) -> Typography:
    """Generate typography settings for the given genre."""
    return get_theme(genre)["typography"]


def generate_asset_prompt(genre: str) -> AssetPrompt:
    """Generate an asset prompt for the given genre."""
    return get_theme(genre)["asset_prompt"]


def generate_design_spec(genre: str) -> DesignSpec:
    """Generate a complete design specification for the given genre."""
    theme = get_theme(genre)
    return DesignSpec(
        palette=theme["palette"],
        hud=theme["hud"],
        typography=theme["typography"],
        asset_prompt=theme["asset_prompt"],
    )