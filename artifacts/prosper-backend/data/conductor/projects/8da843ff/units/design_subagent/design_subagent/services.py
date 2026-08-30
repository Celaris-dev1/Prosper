"""Service functions for generating design specifications by genre."""

from typing import Dict

from .models import ColorPalette, HudLayout, Typography, AssetPrompt, DesignSpec

# Supported genres and their design specifications.
# In a production system, these would be loaded from a database or config.
_DESIGNS: Dict[str, DesignSpec] = {
    "sci-fi": DesignSpec(
        genre="sci-fi",
        palette=ColorPalette(
            primary="#00e5ff",
            secondary="#ff6d00",
            accent="#76ff03",
            background="#0d1117",
            text="#e6edf3",
        ),
        layout=HudLayout(
            positions={
                "health": "bottom-left",
                "ammo": "bottom-right",
                "minimap": "top-right",
                "objective": "top-center",
            },
            scale=1.0,
            opacity=0.85,
        ),
        typography=Typography(
            font_family="Orbitron",
            font_size=18,
            line_height=1.4,
            letter_spacing=0.1,
        ),
        asset_prompt=AssetPrompt(
            prompt="Futuristic sci-fi HUD interface with neon cyan and orange accents, holographic elements, clean lines",
            style="digital art, high contrast",
            resolution="1920x1080",
        ),
    ),
    "fantasy": DesignSpec(
        genre="fantasy",
        palette=ColorPalette(
            primary="#c9a227",
            secondary="#7b2d8e",
            accent="#2e8b57",
            background="#1a1a2e",
            text="#f5f5dc",
        ),
        layout=HudLayout(
            positions={
                "health": "bottom-left",
                "mana": "bottom-right",
                "quest": "top-right",
                "compass": "top-center",
            },
            scale=0.95,
            opacity=0.9,
        ),
        typography=Typography(
            font_family="Cinzel",
            font_size=20,
            line_height=1.5,
            letter_spacing=0.05,
        ),
        asset_prompt=AssetPrompt(
            prompt="Medieval fantasy HUD with ornate gold borders, magical purple accents, parchment textures, runic symbols",
            style="painterly, rich colors",
            resolution="1920x1080",
        ),
    ),
    "horror": DesignSpec(
        genre="horror",
        palette=ColorPalette(
            primary="#8b0000",
            secondary="#2f4f4f",
            accent="#ff4500",
            background="#0a0a0a",
            text="#d3d3d3",
        ),
        layout=HudLayout(
            positions={
                "health": "bottom-left",
                "sanity": "bottom-right",
                "map": "top-right",
                "objective": "top-center",
            },
            scale=0.9,
            opacity=0.75,
        ),
        typography=Typography(
            font_family="Creepster",
            font_size=22,
            line_height=1.3,
            letter_spacing=0.15,
        ),
        asset_prompt=AssetPrompt(
            prompt="Dark horror HUD with blood-red accents, flickering effects, distressed textures, ominous shadows",
            style="gritty, low-light",
            resolution="1920x1080",
        ),
    ),
    "cyberpunk": DesignSpec(
        genre="cyberpunk",
        palette=ColorPalette(
            primary="#ff00ff",
            secondary="#00ffff",
            accent="#ffff00",
            background="#1a1a2e",
            text="#ffffff",
        ),
        layout=HudLayout(
            positions={
                "health": "bottom-left",
                "cyberware": "bottom-right",
                "net": "top-right",
                "objective": "top-center",
            },
            scale=1.05,
            opacity=0.8,
        ),
        typography=Typography(
            font_family="Share Tech Mono",
            font_size=16,
            line_height=1.6,
            letter_spacing=0.2,
        ),
        asset_prompt=AssetPrompt(
            prompt="Cyberpunk HUD with neon pink and cyan glows, glitch effects, digital overlays, futuristic city backdrop",
            style="synthwave, neon",
            resolution="1920x1080",
        ),
    ),
}

SUPPORTED_GENRES = tuple(_DESIGNS.keys())


def _validate_genre(genre: str) -> None:
    """Validate that a genre is supported."""
    if genre not in _DESIGNS:
        raise ValueError(
            f"Unsupported genre '{genre}'. Supported genres: {', '.join(SUPPORTED_GENRES)}"
        )


def get_palette(genre: str) -> ColorPalette:
    """Return the color palette for a genre."""
    _validate_genre(genre)
    return _DESIGNS[genre].palette


def get_layout(genre: str) -> HudLayout:
    """Return the HUD layout for a genre."""
    _validate_genre(genre)
    return _DESIGNS[genre].layout


def get_typography(genre: str) -> Typography:
    """Return the typography settings for a genre."""
    _validate_genre(genre)
    return _DESIGNS[genre].typography


def get_asset_prompt(genre: str) -> AssetPrompt:
    """Return the asset prompt for a genre."""
    _validate_genre(genre)
    return _DESIGNS[genre].asset_prompt


def generate_design(genre: str) -> DesignSpec:
    """Return the complete design specification for a genre."""
    _validate_genre(genre)
    return _DESIGNS[genre]