from .models import (
    Genre,
    PaletteResponse,
    HudLayoutResponse,
    TypographyResponse,
    AssetPromptResponse,
)


def get_palette(genre: Genre) -> PaletteResponse:
    palettes = {
        Genre.RETRO: {
            "primary": "#FF6B35",
            "secondary": "#F7C948",
            "accent": "#4ECDC4",
            "background": "#1A1A2E",
            "text": "#FFFFFF",
        },
        Genre.NEON: {
            "primary": "#FF007F",
            "secondary": "#00F0FF",
            "accent": "#FFD700",
            "background": "#0D0D0D",
            "text": "#FFFFFF",
        },
        Genre.MINIMAL: {
            "primary": "#2C3E50",
            "secondary": "#E74C3C",
            "accent": "#3498DB",
            "background": "#ECF0F1",
            "text": "#2C3E50",
        },
        Genre.VIBRANT: {
            "primary": "#FF5733",
            "secondary": "#33FF57",
            "accent": "#3357FF",
            "background": "#F0F0F0",
            "text": "#000000",
        },
        Genre.DARK: {
            "primary": "#8E44AD",
            "secondary": "#2C3E50",
            "accent": "#E67E22",
            "background": "#1B1B1B",
            "text": "#ECF0F1",
        },
        Genre.PASTEL: {
            "primary": "#FFB3BA",
            "secondary": "#BAFFC9",
            "accent": "#BAE1FF",
            "background": "#FFF5F5",
            "text": "#4A4A4A",
        },
    }
    data = palettes[genre]
    return PaletteResponse(genre=genre, **data)


def get_hud_layout(genre: Genre) -> HudLayoutResponse:
    layouts = {
        Genre.RETRO: {
            "score_position": "top-left",
            "lives_position": "top-right",
            "level_position": "top-center",
            "speed_position": "bottom-left",
            "font_size": 24,
        },
        Genre.NEON: {
            "score_position": "top-left",
            "lives_position": "top-right",
            "level_position": "top-center",
            "speed_position": "bottom-right",
            "font_size": 28,
        },
        Genre.MINIMAL: {
            "score_position": "top-left",
            "lives_position": "top-right",
            "level_position": "top-center",
            "speed_position": "bottom-left",
            "font_size": 20,
        },
        Genre.VIBRANT: {
            "score_position": "top-left",
            "lives_position": "top-right",
            "level_position": "top-center",
            "speed_position": "bottom-right",
            "font_size": 26,
        },
        Genre.DARK: {
            "score_position": "top-left",
            "lives_position": "top-right",
            "level_position": "top-center",
            "speed_position": "bottom-left",
            "font_size": 22,
        },
        Genre.PASTEL: {
            "score_position": "top-left",
            "lives_position": "top-right",
            "level_position": "top-center",
            "speed_position": "bottom-right",
            "font_size": 24,
        },
    }
    data = layouts[genre]
    return HudLayoutResponse(genre=genre, **data)


def get_typography(genre: Genre) -> TypographyResponse:
    fonts = {
        Genre.RETRO: {
            "font_family": "Press Start 2P",
            "heading_size": 32,
            "body_size": 16,
            "weight": "bold",
        },
        Genre.NEON: {
            "font_family": "Orbitron",
            "heading_size": 36,
            "body_size": 18,
            "weight": "bold",
        },
        Genre.MINIMAL: {
            "font_family": "Roboto",
            "heading_size": 28,
            "body_size": 16,
            "weight": "normal",
        },
        Genre.VIBRANT: {
            "font_family": "Montserrat",
            "heading_size": 30,
            "body_size": 16,
            "weight": "bold",
        },
        Genre.DARK: {
            "font_family": "Cinzel",
            "heading_size": 34,
            "body_size": 18,
            "weight": "bold",
        },
        Genre.PASTEL: {
            "font_family": "Quicksand",
            "heading_size": 28,
            "body_size": 16,
            "weight": "normal",
        },
    }
    data = fonts[genre]
    return TypographyResponse(genre=genre, **data)


def get_asset_prompt(genre: Genre, asset_type: str) -> AssetPromptResponse:
    base_prompts = {
        "snake_head": "a stylized snake head sprite, {genre_style}, game asset, pixel art, high contrast, centered",
        "food": "a food pellet sprite, {genre_style}, game asset, pixel art, bright, appealing",
        "background": "a game background, {genre_style}, arcade style, no text, seamless",
        "wall": "a wall tile sprite, {genre_style}, game asset, pixel art, repetitive pattern",
    }
    if asset_type not in base_prompts:
        raise ValueError(f"Unsupported asset type: {asset_type}")

    genre_style = {
        Genre.RETRO: "retro 8-bit, vibrant colors, pixelated",
        Genre.NEON: "neon glow, dark background, cyberpunk",
        Genre.MINIMAL: "minimalist, flat design, clean lines",
        Genre.VIBRANT: "vibrant, saturated colors, dynamic",
        Genre.DARK: "dark fantasy, moody, high contrast",
        Genre.PASTEL: "pastel colors, soft, cute",
    }[genre]

    prompt = base_prompts[asset_type].format(genre_style=genre_style)
    return AssetPromptResponse(genre=genre, asset_type=asset_type, prompt=prompt)