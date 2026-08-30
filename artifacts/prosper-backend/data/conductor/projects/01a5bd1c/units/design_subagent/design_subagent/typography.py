"""
Typography specifications for a given genre.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class FontSpec:
    """A font specification."""
    family: str
    size: int
    weight: str  # "normal", "bold", "bolder", "lighter"
    style: str = "normal"  # "normal", "italic", "oblique"

    def to_dict(self) -> Dict[str, object]:
        return {
            "family": self.family,
            "size": self.size,
            "weight": self.weight,
            "style": self.style,
        }


@dataclass(frozen=True)
class Typography:
    """Typography set for a genre."""
    genre: str
    heading: FontSpec
    body: FontSpec
    ui: FontSpec
    chat: FontSpec

    def generate(self) -> Dict[str, object]:
        return {
            "genre": self.genre,
            "heading": self.heading.to_dict(),
            "body": self.body.to_dict(),
            "ui": self.ui.to_dict(),
            "chat": self.chat.to_dict(),
        }


# Predefined typography per genre.
_GENRE_TYPOGRAPHY: Dict[str, Typography] = {
    "fantasy": Typography(
        genre="fantasy",
        heading=FontSpec("Cinzel", 32, "bold"),
        body=FontSpec("Lora", 16, "normal"),
        ui=FontSpec("Open Sans", 14, "normal"),
        chat=FontSpec("Roboto", 12, "normal"),
    ),
    "sci-fi": Typography(
        genre="sci-fi",
        heading=FontSpec("Orbitron", 28, "bold"),
        body=FontSpec("Exo 2", 16, "normal"),
        ui=FontSpec("Rajdhani", 14, "normal"),
        chat=FontSpec("Share Tech Mono", 12, "normal"),
    ),
    "horror": Typography(
        genre="horror",
        heading=FontSpec("Creepster", 36, "bold"),
        body=FontSpec("Special Elite", 16, "normal"),
        ui=FontSpec("Courier Prime", 14, "normal"),
        chat=FontSpec("VT323", 12, "normal"),
    ),
    "cyberpunk": Typography(
        genre="cyberpunk",
        heading=FontSpec("Audiowide", 30, "bold"),
        body=FontSpec("Rajdhani", 16, "normal"),
        ui=FontSpec("Chakra Petch", 14, "normal"),
        chat=FontSpec("Share Tech Mono", 12, "normal"),
    ),
    "post-apocalyptic": Typography(
        genre="post-apocalyptic",
        heading=FontSpec("Rye", 32, "bold"),
        body=FontSpec("Cutive Mono", 16, "normal"),
        ui=FontSpec("Overlock", 14, "normal"),
        chat=FontSpec("Cutive Mono", 12, "normal"),
    ),
}


class Typography:
    """
    Generates typography for a given genre.
    """

    SUPPORTED_GENRES = set(_GENRE_TYPOGRAPHY.keys())

    def __init__(self, genre: str = "fantasy"):
        self.genre = self._validate_genre(genre)

    def _validate_genre(self, genre: str) -> str:
        if not isinstance(genre, str):
            raise TypeError("genre must be a string")
        genre = genre.strip().lower()
        if genre not in self.SUPPORTED_GENRES:
            raise ValueError(
                f"Unsupported genre '{genre}'. Supported: {sorted(self.SUPPORTED_GENRES)}"
            )
        return genre

    def generate(self) -> Dict[str, object]:
        """Return the typography as a dictionary."""
        return _GENRE_TYPOGRAPHY[self.genre].generate()