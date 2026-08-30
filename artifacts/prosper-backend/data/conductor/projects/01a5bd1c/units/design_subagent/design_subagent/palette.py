"""
Genre-aware color palette generation.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class GenrePalette:
    """A color palette for a specific genre."""
    primary: str
    secondary: str
    accent: str
    background: str
    surface: str
    text: str
    error: str
    warning: str
    success: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "primary": self.primary,
            "secondary": self.secondary,
            "accent": self.accent,
            "background": self.background,
            "surface": self.surface,
            "text": self.text,
            "error": self.error,
            "warning": self.warning,
            "success": self.success,
        }


# Predefined palettes for common genres.
# Colors are hex strings; validated in PaletteGenerator.
_GENRE_PALETTES: Dict[str, GenrePalette] = {
    "fantasy": GenrePalette(
        primary="#6C4AB6",
        secondary="#8D6E63",
        accent="#FFD54F",
        background="#1A1A2E",
        surface="#16213E",
        text="#EAEAEA",
        error="#E74C3C",
        warning="#F39C12",
        success="#2ECC71",
    ),
    "sci-fi": GenrePalette(
        primary="#00E5FF",
        secondary="#2962FF",
        accent="#FF9100",
        background="#0D1117",
        surface="#161B22",
        text="#C9D1D9",
        error="#F85149",
        warning="#D29922",
        success="#3FB950",
    ),
    "horror": GenrePalette(
        primary="#8B0000",
        secondary="#2F4F4F",
        accent="#FF4500",
        background="#0A0A0A",
        surface="#1A1A1A",
        text="#CCCCCC",
        error="#FF0000",
        warning="#FFA500",
        success="#00FF00",
    ),
    "cyberpunk": GenrePalette(
        primary="#FF00FF",
        secondary="#00FFFF",
        accent="#FFFF00",
        background="#120458",
        surface="#1E0A3C",
        text="#E0E0E0",
        error="#FF0040",
        warning="#FFB300",
        success="#00FF9F",
    ),
    "post-apocalyptic": GenrePalette(
        primary="#8B7355",
        secondary="#6B4226",
        accent="#C0A062",
        background="#2B2B2B",
        surface="#3E3E3E",
        text="#D3D3D3",
        error="#B22222",
        warning="#DAA520",
        success="#6B8E23",
    ),
}


class PaletteGenerator:
    """
    Generates a color palette for a given genre.
    """

    SUPPORTED_GENRES = set(_GENRE_PALETTES.keys())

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

    def generate(self) -> Dict[str, str]:
        """Return the palette as a dictionary."""
        return _GENRE_PALETTES[self.genre].to_dict()

    def get_palette_object(self) -> GenrePalette:
        """Return the palette as a GenrePalette dataclass."""
        return _GENRE_PALETTES[self.genre]