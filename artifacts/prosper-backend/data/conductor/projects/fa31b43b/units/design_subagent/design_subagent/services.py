"""Service layer for the design subagent.

Provides genre-aware design generation: color palettes, HUD layouts,
typography, and asset prompts for the Snake Eater Arcade Deluxe R2 game.
"""

from __future__ import annotations

from typing import Dict, List

from .models import AssetPrompt, ColorPalette, DesignSpec, HudLayout, Typography

# Supported genres
SUPPORTED_GENRES = ("retro", "neon", "dark", "candy")

# ---------------------------------------------------------------------------
# Color palettes
# ---------------------------------------------------------------------------

_PALETTES: Dict[str, ColorPalette] = {
    "retro": ColorPalette(
        name="retro",
        background="1a1c2c",
        primary="5d275d",
        secondary="b13e53",
        accent="ef7d57",
        danger="ffcd75",
        success="a7f070",
        text="f4f4f4",
        grid="2d2f45",
    ),
    "neon": ColorPalette(
        name="neon",
        background="0d0221",
        primary="ff3860",
        secondary="00f5d4",
        accent="fcf6bd",
        danger="ff6b6b",
        success="00e676",
        text="e0fbfc",
        grid="1b0a3a",
    ),
    "dark": ColorPalette(
        name="dark",
        background="121212",
        primary="bb86fc",
        secondary="03dac6",
        accent="cf6679",
        danger="ff5252",
        success="69f0ae",
        text="e0e0e0",
        grid="1e1e1e",
    ),
    "candy": ColorPalette(
        name="candy",
        background="ffe8f0",
        primary="ff6f91",
        secondary="ffc75f",
        accent="845ec2",
        danger="ff4d6d",
        success="00c2a8",
        text="3a2e39",
        grid="ffd6e0",
    ),
}

# ---------------------------------------------------------------------------
# HUD layouts
# ---------------------------------------------------------------------------

_HUD_LAYOUTS: Dict[str, HudLayout] = {
    "retro": HudLayout(
        genre="retro",
        score_position="top-left",
        lives_position="top-right",
        level_position="top-center",
        powerup_position="bottom-left",
        message_position="center",
        font_size_scale=1.0,
        padding=12,
    ),
    "neon": HudLayout(
        genre="neon",
        score_position="top-left",
        lives_position="top-right",
        level_position="top-center",
        powerup_position="bottom-left",
        message_position="center",
        font_size_scale=1.1,
        padding=16,
    ),
    "dark": HudLayout(
        genre="dark",
        score_position="top-left",
        lives_position="top-right",
        level_position="top-center",
        powerup_position="bottom-left",
        message_position="center",
        font_size_scale=0.95,
        padding=14,
    ),
    "candy": HudLayout(
        genre="candy",
        score_position="top-left",
        lives_position="top-right",
        level_position="top-center",
        powerup_position="bottom-left",
        message_position="center",
        font_size_scale=1.05,
        padding=10,
    ),
}

# ---------------------------------------------------------------------------
# Typography
# ---------------------------------------------------------------------------

_TYPOGRAPHY: Dict[str, Typography] = {
    "retro": Typography(
        genre="retro",
        font_family="'Press Start 2P', monospace",
        title_size=32,
        hud_size=16,
        body_size=12,
        weight_normal="400",
        weight_bold="700",
    ),
    "neon": Typography(
        genre="neon",
        font_family="'Orbitron', sans-serif",
        title_size=36,
        hud_size=18,
        body_size=14,
        weight_normal="400",
        weight_bold="900",
    ),
    "dark": Typography(
        genre="dark",
        font_family="'Roboto Mono', monospace",
        title_size=30,
        hud_size=15,
        body_size=13,
        weight_normal="400",
        weight_bold="700",
    ),
    "candy": Typography(
        genre="candy",
        font_family="'Baloo 2', cursive",
        title_size=34,
        hud_size=17,
        body_size=14,
        weight_normal="500",
        weight_bold="800",
    ),
}

# ---------------------------------------------------------------------------
# Asset prompts
# ---------------------------------------------------------------------------

_ASSET_PROMPTS: Dict[str, List[AssetPrompt]] = {
    "retro": [
        AssetPrompt(
            kind="snake_head",
            prompt=(
                "16-bit pixel art snake head facing right, retro arcade style, "
                "limited 4-color palette, dark background, crisp edges"
            ),
            style_tags=["pixel-art", "16-bit", "retro", "arcade"],
        ),
        AssetPrompt(
            kind="apple",
            prompt=(
                "16-bit pixel art red apple with a single leaf, retro arcade "
                "style, limited palette, dark background"
            ),
            style_tags=["pixel-art", "16-bit", "retro"],
        ),
        AssetPrompt(
            kind="shield",
            prompt=(
                "16-bit pixel art glowing blue shield power-up icon, retro "
                "arcade style, limited palette"
            ),
            style_tags=["pixel-art", "16-bit", "retro", "power-up"],
        ),
        AssetPrompt(
            kind="maze_wall",
            prompt=(
                "16-bit pixel art brick wall tile, retro arcade style, muted "
                "colors, seamless tileable"
            ),
            style_tags=["pixel-art", "16-bit", "retro", "tile"],
        ),
    ],
    "neon": [
        AssetPrompt(
            kind="snake_head",
            prompt=(
                "glowing neon snake head with cyan outline on dark background, "
                "synthwave style, high contrast"
            ),
            style_tags=["neon", "synthwave", "glow", "vector"],
        ),
        AssetPrompt(
            kind="apple",
            prompt=(
                "glowing neon pink apple with magenta glow, synthwave style, "
                "dark background"
            ),
            style_tags=["neon", "synthwave", "glow"],
        ),
        AssetPrompt(
            kind="shield",
            prompt=(
                "glowing neon cyan shield power-up icon, synthwave style, "
                "dark background"
            ),
            style_tags=["neon", "synthwave", "glow", "power-up"],
        ),
        AssetPrompt(
            kind="maze_wall",
            prompt=(
                "neon grid wall tile with purple glow, synthwave style, "
                "seamless tileable"
            ),
            style_tags=["neon", "synthwave", "glow", "tile"],
        ),
    ],
    "dark": [
        AssetPrompt(
            kind="snake_head",
            prompt=(
                "minimalist dark-mode snake head, flat design, muted purple "
                "accent, subtle shadow"
            ),
            style_tags=["flat", "minimal", "dark-mode"],
        ),
        AssetPrompt(
            kind="apple",
            prompt=(
                "minimalist dark-mode apple, flat design, muted red accent, "
                "subtle shadow"
            ),
            style_tags=["flat", "minimal", "dark-mode"],
        ),
        AssetPrompt(
            kind="shield",
            prompt=(
                "minimalist dark-mode shield power-up icon, flat design, "
                "teal accent"
            ),
            style_tags=["flat", "minimal", "dark-mode", "power-up"],
        ),
        AssetPrompt(
            kind="maze_wall",
            prompt=(
                "minimalist dark-mode wall tile, flat design, subtle grid "
                "pattern, seamless"
            ),
            style_tags=["flat", "minimal", "dark-mode", "tile"],
        ),
    ],
    "candy": [
        AssetPrompt(
            kind="snake_head",
            prompt=(
                "cute cartoon snake head with big eyes, pastel candy colors, "
                "rounded shapes, friendly"
            ),
            style_tags=["cartoon", "cute", "pastel", "candy"],
        ),
        AssetPrompt(
            kind="apple",
            prompt=(
                "cute cartoon apple with a smile, pastel candy colors, "
                "rounded shapes"
            ),
            style_tags=["cartoon", "cute", "pastel"],
        ),
        AssetPrompt(
            kind="shield",
            prompt=(
                "cute cartoon shield power-up icon, pastel candy colors, "
                "sparkly"
            ),
            style_tags=["cartoon", "cute", "pastel", "power-up"],
        ),
        AssetPrompt(
            kind="maze_wall",
            prompt=(
                "cute cartoon candy wall tile, pastel colors, seamless "
                "tileable, rounded"
            ),
            style_tags=["cartoon", "cute", "pastel", "tile"],
        ),
    ],
}


def validate_genre(genre: str) -> str:
    """Validate and normalize a genre name.

    Raises ValueError for unsupported genres.
    """
    if not isinstance(genre, str):
        raise ValueError("genre must be a string")
    normalized = genre.strip().lower()
    if normalized not in SUPPORTED_GENRES:
        raise ValueError(
            f"unsupported genre '{genre}'; supported genres: "
            f"{', '.join(SUPPORTED_GENRES)}"
        )
    return normalized


def get_palette(genre: str) -> ColorPalette:
    """Return the color palette for a genre."""
    return _PALETTES[validate_genre(genre)]


def get_hud_layout(genre: str) -> HudLayout:
    """Return the HUD layout for a genre."""
    return _HUD_LAYOUTS[validate_genre(genre)]


def get_typography(genre: str) -> Typography:
    """Return the typography for a genre."""
    return _TYPOGRAPHY[validate_genre(genre)]


def get_asset_prompts(genre: str) -> List[AssetPrompt]:
    """Return the asset prompts for a genre."""
    return list(_ASSET_PROMPTS[validate_genre(genre)])


def build_design_spec(genre: str) -> DesignSpec:
    """Build a complete design specification for a genre."""
    normalized = validate_genre(genre)
    return DesignSpec(
        genre=normalized,
        palette=get_palette(normalized),
        hud=get_hud_layout(normalized),
        typography=get_typography(normalized),
        asset_prompts=get_asset_prompts(normalized),
    )


def list_genres() -> List[str]:
    """Return the list of supported genres."""
    return list(SUPPORTED_GENRES)