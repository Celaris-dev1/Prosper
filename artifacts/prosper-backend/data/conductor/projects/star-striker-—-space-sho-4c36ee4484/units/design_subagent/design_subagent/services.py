"""Service functions to generate design specifications."""

from .models import (
    ColorPalette,
    HUDLayout,
    Typography,
    AssetPrompts,
    DesignSpec,
)

# Genre-specific design data
_DESIGNS = {
    "space": {
        "palette": ColorPalette(
            primary="#00BFFF",
            secondary="#1E90FF",
            accent="#FFD700",
            background="#0B0C10",
            foreground="#FFFFFF",
            player="#00FF7F",
            enemy="#FF4500",
            asteroid="#8B4513",
            bullet="#FFFF00",
            enemy_bullet="#FF69B4",
        ),
        "hud": HUDLayout(
            score={"x": 20, "y": 20, "font_size": 24},
            lives={"x": 20, "y": 60, "icon_size": 24},
            health={"x": 20, "y": 100, "bar_width": 200, "bar_height": 20},
            wave={"x": 20, "y": 140, "font_size": 20},
            message={"x": 400, "y": 300, "font_size": 36},
        ),
        "typography": Typography(
            font_family="Orbitron, sans-serif",
            title_size=48,
            subtitle_size=32,
            body_size=18,
            hud_size=24,
            bold_weight=700,
            normal_weight=400,
        ),
        "asset_prompts": AssetPrompts(
            player_ship="Top-down view of a sleek futuristic spaceship, blue and white, with glowing engines, on transparent background",
            enemy_ship="Top-down view of an aggressive alien fighter, red and black, with sharp edges, on transparent background",
            asteroid="Top-down view of a rocky asteroid, gray with craters, on transparent background",
            background="Deep space background with stars, nebulae, and distant galaxies, dark blue and purple",
            bullet="Small glowing yellow energy bolt, top-down view, on transparent background",
            explosion="Explosion effect with orange and yellow flames, transparent background",
        ),
    },
    # Additional genres can be added here
}

_ALLOWED_GENRES = tuple(_DESIGNS.keys())


def _validate_genre(genre: str) -> str:
    """Validate genre and return normalized key."""
    genre = genre.strip().lower()
    if genre not in _ALLOWED_GENRES:
        raise ValueError(f"Unsupported genre '{genre}'. Allowed: {', '.join(_ALLOWED_GENRES)}")
    return genre


def generate_color_palette(genre: str) -> ColorPalette:
    """Return the color palette for a genre."""
    genre = _validate_genre(genre)
    return _DESIGNS[genre]["palette"]


def generate_hud_layout(genre: str) -> HUDLayout:
    """Return the HUD layout for a genre."""
    genre = _validate_genre(genre)
    return _DESIGNS[genre]["hud"]


def generate_typography(genre: str) -> Typography:
    """Return the typography for a genre."""
    genre = _validate_genre(genre)
    return _DESIGNS[genre]["typography"]


def generate_asset_prompts(genre: str) -> AssetPrompts:
    """Return the asset prompts for a genre."""
    genre = _validate_genre(genre)
    return _DESIGNS[genre]["asset_prompts"]


def generate_full_design(genre: str) -> DesignSpec:
    """Return the complete design specification for a genre."""
    genre = _validate_genre(genre)
    return DesignSpec(
        genre=genre,
        palette=generate_color_palette(genre),
        hud=generate_hud_layout(genre),
        typography=generate_typography(genre),
        asset_prompts=generate_asset_prompts(genre),
    )