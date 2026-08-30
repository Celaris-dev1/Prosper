"""Asset prompt generation for game assets."""

from typing import Dict, List

# Base prompts for asset types per genre.
# Each genre has a dict of asset_type -> list of prompt templates.
ASSET_PROMPTS: Dict[str, Dict[str, List[str]]] = {
    "fantasy": {
        "environment": [
            "a majestic fantasy landscape with {feature}",
            "an ancient enchanted forest with {feature}",
            "a medieval castle on a hill with {feature}",
        ],
        "character": [
            "a heroic knight in shining armor with {feature}",
            "a mysterious wizard with a staff and {feature}",
            "an elven archer with {feature}",
        ],
        "item": [
            "a legendary sword with {feature}",
            "a magical amulet with {feature}",
            "a spellbook with {feature}",
        ],
    },
    "sci-fi": {
        "environment": [
            "a futuristic cityscape with neon lights and {feature}",
            "an alien planet with strange flora and {feature}",
            "a space station orbiting a planet with {feature}",
        ],
        "character": [
            "a space marine in powered armor with {feature}",
            "an android with glowing eyes and {feature}",
            "a cybernetic pilot with {feature}",
        ],
        "item": [
            "a plasma rifle with {feature}",
            "a holographic map device with {feature}",
            "a cybernetic implant with {feature}",
        ],
    },
    "horror": {
        "environment": [
            "a haunted mansion with {feature}",
            "a dark forest with fog and {feature}",
            "an abandoned asylum with {feature}",
        ],
        "character": [
            "a ghostly apparition with {feature}",
            "a zombie with {feature}",
            "a demonic entity with {feature}",
        ],
        "item": [
            "a cursed artifact with {feature}",
            "a bloody knife with {feature}",
            "a mysterious journal with {feature}",
        ],
    },
    "cyberpunk": {
        "environment": [
            "a neon-lit cyberpunk street with {feature}",
            "a high-tech corporate tower with {feature}",
            "a dark alley with holographic ads and {feature}",
        ],
        "character": [
            "a cyberpunk hacker with {feature}",
            "a street samurai with {feature}",
            "a cyber-enhanced mercenary with {feature}",
        ],
        "item": [
            "a cyberdeck with {feature}",
            "a smart weapon with {feature}",
            "a neural implant with {feature}",
        ],
    },
    "steampunk": {
        "environment": [
            "a Victorian-era city with steam-powered machines and {feature}",
            "an airship dock with {feature}",
            "a clockwork factory with {feature}",
        ],
        "character": [
            "an inventor with goggles and {feature}",
            "a steam-powered automaton with {feature}",
            "a Victorian explorer with {feature}",
        ],
        "item": [
            "a brass pocket watch with {feature}",
            "a steam-powered pistol with {feature}",
            "a mechanical gear with {feature}",
        ],
    },
    "postapocalyptic": {
        "environment": [
            "a ruined city overgrown with vegetation and {feature}",
            "a desert wasteland with {feature}",
            "an abandoned bunker with {feature}",
        ],
        "character": [
            "a scavenger with gas mask and {feature}",
            "a mutated survivor with {feature}",
            "a raider with makeshift armor and {feature}",
        ],
        "item": [
            "a rusted weapon with {feature}",
            "a radiation detector with {feature}",
            "a water purification device with {feature}",
        ],
    },
}

DEFAULT_GENRE = "fantasy"
DEFAULT_ASSET_TYPE = "environment"


def get_asset_prompt(genre: str, asset_type: str, feature: str = "epic details") -> str:
    """
    Generate an asset prompt for a given genre and asset type.

    Args:
        genre: The genre name (case-insensitive).
        asset_type: The type of asset (e.g., 'environment', 'character', 'item').
        feature: A descriptive feature to include in the prompt.

    Returns:
        A string prompt suitable for image generation.

    Raises:
        ValueError: If genre or asset_type is not supported.
    """
    if not isinstance(genre, str) or not isinstance(asset_type, str):
        raise TypeError("genre and asset_type must be strings")
    genre_key = genre.strip().lower()
    asset_key = asset_type.strip().lower()
    if genre_key not in ASSET_PROMPTS:
        raise ValueError(f"Unsupported genre: {genre}. Supported genres: {', '.join(ASSET_PROMPTS.keys())}")
    if asset_key not in ASSET_PROMPTS[genre_key]:
        raise ValueError(f"Unsupported asset type: {asset_type}. Supported types: {', '.join(ASSET_PROMPTS[genre_key].keys())}")
    # Pick a deterministic prompt based on feature hash to keep consistency.
    import hashlib
    prompt_list = ASSET_PROMPTS[genre_key][asset_key]
    idx = int(hashlib.md5(feature.encode()).hexdigest(), 16) % len(prompt_list)
    return prompt_list[idx].format(feature=feature)