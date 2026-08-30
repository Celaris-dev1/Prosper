"""Design generation helpers for the Design Subagent."""

from typing import Dict, List, Tuple

# Genre definitions
GENRES = ["fantasy", "sci-fi", "horror", "casual", "sports"]

# Base palettes per genre (5 colors: primary, secondary, accent, background, text)
PALETTES = {
    "fantasy": ["#8B4513", "#D2B48C", "#FFD700", "#2F4F4F", "#F5F5DC"],
    "sci-fi": ["#00FFFF", "#FF00FF", "#00FF00", "#000000", "#FFFFFF"],
    "horror": ["#8B0000", "#2F2F2F", "#FF0000", "#1A1A1A", "#CCCCCC"],
    "casual": ["#FFB6C1", "#87CEEB", "#FFD700", "#FFFFFF", "#333333"],
    "sports": ["#FF4500", "#00FF7F", "#FFFF00", "#000080", "#FFFFFF"],
}

# Typography per genre
TYPOGRAPHY = {
    "fantasy": {
        "font_family": "Georgia, serif",
        "heading_size": 32,
        "body_size": 16,
        "accent_style": "bold italic",
    },
    "sci-fi": {
        "font_family": "Courier New, monospace",
        "heading_size": 28,
        "body_size": 14,
        "accent_style": "bold",
    },
    "horror": {
        "font_family": "Impact, sans-serif",
        "heading_size": 36,
        "body_size": 18,
        "accent_style": "bold",
    },
    "casual": {
        "font_family": "Comic Sans MS, cursive",
        "heading_size": 24,
        "body_size": 14,
        "accent_style": "italic",
    },
    "sports": {
        "font_family": "Arial, sans-serif",
        "heading_size": 30,
        "body_size": 16,
        "accent_style": "bold",
    },
}

# Asset prompts per genre
ASSET_PROMPTS = {
    "fantasy": [
        "A heroic knight character, detailed armor, fantasy style",
        "A dragon enemy, scales, fire breath, fantasy art",
        "A mystical forest background, ancient trees, magical glow",
        "A treasure chest, gold coins, ornate design",
    ],
    "sci-fi": [
        "A futuristic space marine, sleek armor, neon lights",
        "An alien creature, tentacles, glowing eyes, sci-fi",
        "A space station interior, holographic displays, metallic",
        "A laser gun, energy cells, futuristic design",
    ],
    "horror": [
        "A ghostly figure, translucent, eerie glow",
        "A zombie enemy, decaying flesh, dark atmosphere",
        "A haunted mansion background, broken windows, fog",
        "A bloody knife, rusty, horror movie prop",
    ],
    "casual": [
        "A cute cartoon character, big eyes, friendly smile",
        "A playful animal enemy, silly expression",
        "A bright sunny meadow background, flowers, blue sky",
        "A power-up star, sparkles, cheerful",
    ],
    "sports": [
        "An athletic character, sporty outfit, dynamic pose",
        "A rival team player, competitive look",
        "A stadium background, cheering crowd, floodlights",
        "A trophy, gold, victory symbol",
    ],
}

def get_palette(genre: str) -> List[str]:
    """Return the color palette for a genre."""
    if genre not in PALETTES:
        raise ValueError(f"Unsupported genre: {genre}")
    return PALETTES[genre]

def get_typography(genre: str) -> Dict[str, object]:
    """Return typography settings for a genre."""
    if genre not in TYPOGRAPHY:
        raise ValueError(f"Unsupported genre: {genre}")
    return TYPOGRAPHY[genre]

def get_asset_prompts(genre: str) -> List[str]:
    """Return asset generation prompts for a genre."""
    if genre not in ASSET_PROMPTS:
        raise ValueError(f"Unsupported genre: {genre}")
    return ASSET_PROMPTS[genre]

def get_hud_layout(genre: str, screen_size: Tuple[int, int]) -> Dict[str, object]:
    """Return HUD layout positions for a genre and screen size."""
    if genre not in GENRES:
        raise ValueError(f"Unsupported genre: {genre}")
    width, height = screen_size
    # Validate screen size
    if width <= 0 or height <= 0:
        raise ValueError("Screen size must be positive integers")
    # Base layout: health bar top-left, score top-right, minimap bottom-right, etc.
    # Adjust positions based on screen size
    hud = {
        "health_bar": {
            "x": int(width * 0.02),
            "y": int(height * 0.02),
            "width": int(width * 0.2),
            "height": int(height * 0.03),
        },
        "score": {
            "x": int(width * 0.8),
            "y": int(height * 0.02),
            "font_size": int(height * 0.03),
        },
        "minimap": {
            "x": int(width * 0.8),
            "y": int(height * 0.7),
            "width": int(width * 0.15),
            "height": int(height * 0.15),
        },
        "inventory": {
            "x": int(width * 0.02),
            "y": int(height * 0.8),
            "width": int(width * 0.2),
            "height": int(height * 0.1),
        },
    }
    # Add genre-specific styling
    palette = get_palette(genre)
    typography = get_typography(genre)
    hud["health_bar"]["color"] = palette[0]
    hud["score"]["color"] = palette[2]
    hud["score"]["font_family"] = typography["font_family"]
    hud["minimap"]["border_color"] = palette[1]
    hud["inventory"]["background_color"] = palette[3]
    return hud

def generate_design_spec(genre: str, screen_size: Tuple[int, int]) -> Dict[str, object]:
    """Generate a complete design specification for a genre and screen size."""
    return {
        "genre": genre,
        "screen_size": list(screen_size),
        "palette": get_palette(genre),
        "typography": get_typography(genre),
        "hud_layout": get_hud_layout(genre, screen_size),
        "asset_prompts": get_asset_prompts(genre),
    }