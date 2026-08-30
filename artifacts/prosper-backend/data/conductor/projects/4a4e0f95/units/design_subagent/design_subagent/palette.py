"""Genre-aware color palette generation."""

from typing import Dict, List

# Define palettes for each genre
PALETTES: Dict[str, List[str]] = {
    "fantasy": ["#2E1A47", "#4B2E83", "#7B5EA7", "#B8A9C9", "#E8D5F5"],
    "sci-fi": ["#0D1B2A", "#1B263B", "#415A77", "#778DA9", "#E0E1DD"],
    "horror": ["#1A1A1A", "#3A0D0D", "#6B1D1D", "#A64B4B", "#D9B3B3"],
    "casual": ["#FF6B6B", "#FFD93D", "#6BCB77", "#4D96FF", "#FF9F1C"],
    "retro": ["#2D2D2D", "#FF2E63", "#08D9D6", "#252A34", "#EAEAEA"],
}

DEFAULT_PALETTE = ["#333333", "#666666", "#999999", "#CCCCCC", "#FFFFFF"]

def get_palette(genre: str) -> List[str]:
    """Return a color palette for the given genre."""
    if not isinstance(genre, str) or not genre.strip():
        raise ValueError("Genre must be a non-empty string")
    genre_key = genre.strip().lower()
    return PALETTES.get(genre_key, DEFAULT_PALETTE)