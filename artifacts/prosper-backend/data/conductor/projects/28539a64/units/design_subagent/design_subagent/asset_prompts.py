"""
Asset generation prompts for the given genre.
"""

_ASSET_PROMPTS = {
    "fantasy": [
        "A heroic warrior character sprite, front-facing, full body, vibrant colors, fantasy style, transparent background",
        "A mystical forest tileset, top-down view, 32x32 tiles, lush greens and browns, fantasy theme",
        "A glowing magic sword icon, 64x64, high contrast, fantasy UI element",
        "A dragon boss sprite, side view, detailed scales, fire breath, fantasy art style",
        "A medieval castle background, parallax layers, dark sky with stars, fantasy atmosphere",
    ],
    "sci-fi": [
        "A futuristic soldier character sprite, front-facing, full body, sleek armor, neon accents, sci-fi style",
        "A space station tileset, top-down view, 32x32 tiles, metallic surfaces, blue and gray tones",
        "A plasma rifle icon, 64x64, glowing energy core, sci-fi UI element",
        "A robotic enemy sprite, side view, mechanical parts, red glowing eyes, sci-fi art style",
        "A distant planet background, parallax layers, starfield, purple nebula, sci-fi atmosphere",
    ],
    "cyberpunk": [
        "A cyberpunk hacker character sprite, front-facing, full body, neon jacket, cybernetic implants, cyberpunk style",
        "A neon city tileset, top-down view, 32x32 tiles, dark streets, neon signs, rain reflections",
        "A digital virus icon, 64x64, glitch effect, neon green, cyberpunk UI element",
        "A cybernetic guard enemy sprite, side view, chrome body, red visor, cyberpunk art style",
        "A rainy night city background, parallax layers, neon lights, dark alleys, cyberpunk atmosphere",
    ],
    "post-apocalyptic": [
        "A rugged survivor character sprite, front-facing, full body, worn leather, gas mask, post-apocalyptic style",
        "A ruined city tileset, top-down view, 32x32 tiles, rubble, rusted metal, overgrown vegetation",
        "A scrap metal icon, 64x64, rusty texture, post-apocalyptic UI element",
        "A mutated beast enemy sprite, side view, twisted limbs, glowing eyes, post-apocalyptic art style",
        "A desert wasteland background, parallax layers, ruined buildings, dust storm, post-apocalyptic atmosphere",
    ],
}


def get_asset_prompts(genre: str) -> list:
    """
    Returns a list of asset generation prompts for the given genre.

    Args:
        genre: One of the supported genres.

    Returns:
        list of strings, each a prompt for generating an asset.
    """
    genre = genre.lower()
    if genre not in _ASSET_PROMPTS:
        raise ValueError(f"Unsupported genre '{genre}'. Must be one of {sorted(_ASSET_PROMPTS.keys())}")
    return _ASSET_PROMPTS[genre]