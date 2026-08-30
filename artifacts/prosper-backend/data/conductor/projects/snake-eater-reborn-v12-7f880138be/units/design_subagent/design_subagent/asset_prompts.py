"""Asset prompt generation for Snake Eater Reborn."""

from dataclasses import dataclass
from typing import Dict, Final, List

@dataclass(frozen=True)
class AssetPrompt:
    """A prompt for generating a game asset."""
    name: str
    description: str
    prompt: str

_ASSET_PROMPTS: Final[Dict[str, List[AssetPrompt]]] = {
    "desert": [
        AssetPrompt(
            name="snake",
            description="The player-controlled snake.",
            prompt="A stylized desert snake with a sandy texture, coiled and ready to strike, vibrant colors, game asset, 2D top-down view.",
        ),
        AssetPrompt(
            name="food",
            description="The food pellet the snake eats.",
            prompt="A glowing green cactus fruit, small and round, with a bright glow, game asset, 2D top-down view.",
        ),
        AssetPrompt(
            name="background",
            description="The desert background.",
            prompt="A vast desert landscape with dunes, cacti, and a clear sky, warm colors, game background, 2D top-down view.",
        ),
    ],
    "forest": [
        AssetPrompt(
            name="snake",
            description="The player-controlled snake.",
            prompt="A green forest snake with leaf-like patterns, coiled, game asset, 2D top-down view.",
        ),
        AssetPrompt(
            name="food",
            description="The food pellet the snake eats.",
            prompt="A bright red apple, small and shiny, game asset, 2D top-down view.",
        ),
        AssetPrompt(
            name="background",
            description="The forest background.",
            prompt="A dense green forest with trees and ferns, dappled sunlight, game background, 2D top-down view.",
        ),
    ],
    "cyberpunk": [
        AssetPrompt(
            name="snake",
            description="The player-controlled snake.",
            prompt="A neon-lit cybernetic snake with glowing circuits, game asset, 2D top-down view.",
        ),
        AssetPrompt(
            name="food",
            description="The food pellet the snake eats.",
            prompt="A glowing digital energy orb, pulsing with neon light, game asset, 2D top-down view.",
        ),
        AssetPrompt(
            name="background",
            description="The cyberpunk background.",
            prompt="A futuristic cityscape with neon signs, rain-slicked streets, game background, 2D top-down view.",
        ),
    ],
    "ocean": [
        AssetPrompt(
            name="snake",
            description="The player-controlled snake.",
            prompt="A blue sea snake with scales that shimmer like water, game asset, 2D top-down view.",
        ),
        AssetPrompt(
            name="food",
            description="The food pellet the snake eats.",
            prompt="A glowing pearl, small and luminous, game asset, 2D top-down view.",
        ),
        AssetPrompt(
            name="background",
            description="The ocean background.",
            prompt="An underwater scene with coral reefs, fish, and light rays, game background, 2D top-down view.",
        ),
    ],
}

_DEFAULT_GENRE: Final[str] = "desert"

def generate_asset_prompts(genre: str) -> List[AssetPrompt]:
    """
    Return asset prompts for the given genre.

    Args:
        genre: The game genre (case-insensitive).

    Returns:
        A list of AssetPrompt instances.

    Raises:
        ValueError: If genre is not a non-empty string.
    """
    if not isinstance(genre, str) or not genre.strip():
        raise ValueError("genre must be a non-empty string")
    normalized = genre.strip().lower()
    return _ASSET_PROMPTS.get(normalized, _ASSET_PROMPTS[_DEFAULT_GENRE])