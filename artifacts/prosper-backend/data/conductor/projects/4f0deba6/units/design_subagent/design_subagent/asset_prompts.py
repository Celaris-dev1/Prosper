"""
Asset generation prompts for the game.
"""

from typing import List


def get_asset_prompts(genre: str) -> List[str]:
    """
    Return a list of asset generation prompts for the given genre.

    Each prompt is a descriptive string suitable for an image generation model.
    """
    from .design_data import _validate_genre
    genre = _validate_genre(genre)

    # Base prompts shared across genres
    base_prompts = [
        "Player character sprite, side view, 32x32 pixels, transparent background",
        "Platform tile, 32x32 pixels, seamless, top-down perspective",
        "Coin sprite, 16x16 pixels, golden, spinning animation",
        "Obstacle hazard sprite, 32x32 pixels, spiky, dangerous",
        "Background layer, 800x600 pixels, parallax, atmospheric",
    ]

    # Genre-specific modifiers
    genre_modifiers = {
        "platformer": "bright, cartoonish, vibrant colors, retro 8-bit style",
        "rpg": "dark fantasy, detailed, medieval, rich colors",
        "puzzle": "clean, minimalist, geometric shapes, pastel colors",
        "shooter": "futuristic, neon, high contrast, sci-fi",
    }

    modifier = genre_modifiers[genre]
    return [f"{prompt}, {modifier}" for prompt in base_prompts]