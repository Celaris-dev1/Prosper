"""Typography specifications for the design subagent.

Provides genre-aware font choices and sizes for the phaser game.
"""

from dataclasses import dataclass
from typing import Dict

from palette import validate_genre


@dataclass(frozen=True)
class TypographySpec:
    """Immutable typography specification."""

    font_family: str
    base_size: int
    heading_size: int
    subheading_size: int
    weight_normal: str
    weight_bold: str


# Typography per genre.
TYPOGRAPHY: Dict[str, TypographySpec] = {
    "space": TypographySpec(
        font_family="Orbitron, sans-serif",
        base_size=16,
        heading_size=32,
        subheading_size=24,
        weight_normal="400",
        weight_bold="700",
    ),
    "fantasy": TypographySpec(
        font_family="Cinzel, serif",
        base_size=18,
        heading_size=36,
        subheading_size=28,
        weight_normal="400",
        weight_bold="700",
    ),
    "cyberpunk": TypographySpec(
        font_family="Share Tech Mono, monospace",
        base_size=16,
        heading_size=34,
        subheading_size=26,
        weight_normal="400",
        weight_bold="700",
    ),
    "retro": TypographySpec(
        font_family="Press Start 2P, cursive",
        base_size=14,
        heading_size=28,
        subheading_size=20,
        weight_normal="400",
        weight_bold="700",
    ),
    "minimal": TypographySpec(
        font_family="Inter, sans-serif",
        base_size=16,
        heading_size=30,
        subheading_size=22,
        weight_normal="400",
        weight_bold="600",
    ),
}


def get_typography(genre: str) -> TypographySpec:
    """Return typography spec for a given genre.

    Args:
        genre: One of the supported genres.

    Returns:
        TypographySpec instance.

    Raises:
        ValueError: If genre is not supported.
    """
    validate_genre(genre)
    return TYPOGRAPHY[genre]