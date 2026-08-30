from dataclasses import dataclass
from typing import Dict

@dataclass(frozen=True)
class Typography:
    font_family: str
    sizes: Dict[str, int]
    weights: Dict[str, int]

class TypographyGenerator:
    """Generates typography settings for the game UI."""

    _DEFAULT = Typography(
        font_family="Orbitron, sans-serif",
        sizes={
            "title": 48,
            "subtitle": 32,
            "body": 18,
            "label": 14,
            "small": 12
        },
        weights={
            "thin": 100,
            "light": 300,
            "normal": 400,
            "medium": 500,
            "bold": 700,
            "black": 900
        }
    )

    @classmethod
    def generate(cls, genre: str = "storm_riders") -> Typography:
        """Return typography settings, possibly genre-specific."""
        genre = genre.lower().strip()
        if genre == "cyberpunk":
            return Typography(
                font_family="Rajdhani, sans-serif",
                sizes=cls._DEFAULT.sizes,
                weights=cls._DEFAULT.weights
            )
        if genre == "post-apocalyptic":
            return Typography(
                font_family="Special Elite, monospace",
                sizes=cls._DEFAULT.sizes,
                weights=cls._DEFAULT.weights
            )
        return cls._DEFAULT