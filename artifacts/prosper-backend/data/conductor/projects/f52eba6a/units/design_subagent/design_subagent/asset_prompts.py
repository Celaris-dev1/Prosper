"""
Asset prompt generation for Storm Riders.
Creates detailed text prompts for AI-based asset generation (e.g., images, 3D models).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass(frozen=True)
class AssetPrompt:
    """A generated asset prompt."""
    asset_type: str
    genre: str
    prompt: str


class AssetPromptGenerator:
    """
    Generates asset prompts based on genre and asset type.
    """

    # Base descriptions per genre to inject into prompts.
    _GENRE_CONTEXT: Dict[str, str] = {
        "cyberpunk": "a neon-lit cyberpunk megacity with holographic advertisements, rain-slicked streets, and high-tech hovervehicles",
        "post_apocalyptic": "a ruined post-apocalyptic megacity with crumbling skyscrapers, rusted vehicles, and overgrown vegetation",
        "neon_noir": "a dark neon-noir cityscape with moody lighting, purple and magenta glows, and a mysterious atmosphere",
        "industrial": "a gritty industrial wasteland with heavy machinery, smoke stacks, and utilitarian structures",
    }

    # Specific prompt templates per asset type.
    _ASSET_TEMPLATES: Dict[str, str] = {
        "vehicle": "Design a {genre} hovervehicle for an isometric action RPG. The vehicle should be {genre_context}. Include detailed armor plating, glowing thrusters, and a cockpit. Style: {genre}.",
        "enemy": "Create a hostile enemy unit for a {genre} action RPG. The enemy should fit the {genre_context} setting. Design its silhouette, armor, and weaponry. Style: {genre}.",
        "weapon": "Design a twin-stick shooter weapon for a {genre} game. The weapon should be {genre_context}. Include sci-fi elements and a distinct silhouette. Style: {genre}.",
        "environment": "Create an environment asset for a {genre} isometric game. The scene should depict {genre_context}. Include salvageable tech, debris, and atmospheric lighting. Style: {genre}.",
        "character": "Design a playable character for a {genre} action RPG. The character should be a scavenger or pilot, fitting the {genre_context} world. Include gear and a hovervehicle suit. Style: {genre}.",
        "ui_icon": "Generate a UI icon for a {genre} game. The icon should represent an ability or item, with a {genre} aesthetic. Use bold shapes and clear readability. Style: {genre}.",
    }

    def __init__(self, default_genre: str = "cyberpunk") -> None:
        """
        Initialize the generator with a default genre.

        Args:
            default_genre: The genre to use if none is specified.
        """
        self.default_genre = default_genre

    def generate(self, asset_type: str, genre: Optional[str] = None, description: Optional[str] = None) -> AssetPrompt:
        """
        Generate an asset prompt.

        Args:
            asset_type: Type of asset (e.g., 'vehicle', 'enemy', 'weapon', 'environment', 'character', 'ui_icon').
            genre: Optional genre override; defaults to the generator's default.
            description: Optional extra description to append.

        Returns:
            An AssetPrompt instance.

        Raises:
            ValueError: If asset_type or genre is not supported.
        """
        if genre is None:
            genre = self.default_genre

        key = genre.strip().lower().replace(" ", "_")
        if key not in self._GENRE_CONTEXT:
            raise ValueError(
                f"Unknown genre '{genre}'. Available: {', '.join(sorted(self._GENRE_CONTEXT))}"
            )

        asset_key = asset_type.strip().lower().replace(" ", "_")
        if asset_key not in self._ASSET_TEMPLATES:
            raise ValueError(
                f"Unknown asset type '{asset_type}'. Available: {', '.join(sorted(self._ASSET_TEMPLATES))}"
            )

        genre_context = self._GENRE_CONTEXT[key]
        template = self._ASSET_TEMPLATES[asset_key]
        prompt = template.format(genre=genre, genre_context=genre_context)

        if description:
            prompt += f" Additional details: {description}"

        return AssetPrompt(asset_type=asset_key, genre=key, prompt=prompt)

    def list_asset_types(self) -> list[str]:
        """Return all supported asset types."""
        return sorted(self._ASSET_TEMPLATES.keys())

    def list_genres(self) -> list[str]:
        """Return all supported genres."""
        return sorted(self._GENRE_CONTEXT.keys())