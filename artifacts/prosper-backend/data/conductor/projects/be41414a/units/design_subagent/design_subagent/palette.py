"""Genre-aware color palette generation."""
from typing import Dict
from .genres import SUPPORTED_GENRES

PALETTES: Dict[str, Dict] = {
    "fantasy": {
        "palette": ["#2E4A62", "#8B5E3C", "#C9A227", "#6B8E23", "#F5F5DC"],
        "description": "Earthy tones with gold and green accents, evoking medieval fantasy.",
    },
    "sci-fi": {
        "palette": ["#0D1B2A", "#1B263B", "#415A77", "#778DA9", "#E0E1DD"],
        "description": "Cool blues and grays with high contrast, futuristic and clean.",
    },
    "horror": {
        "palette": ["#1A1A1A", "#3E0000", "#6B0000", "#8B0000", "#C0C0C0"],
        "description": "Dark reds and blacks with metallic highlights, ominous and tense.",
    },
    "cyberpunk": {
        "palette": ["#0F0F23", "#FF00FF", "#00FFFF", "#FFD700", "#1A1A1A"],
        "description": "Neon magenta and cyan on dark backgrounds, vibrant and edgy.",
    },
    "steampunk": {
        "palette": ["#3B2F2F", "#8B4513", "#D2B48C", "#A0522D", "#F5DEB3"],
        "description": "Brass, copper, and leather tones with warm browns and creams.",
    },
    "post-apocalyptic": {
        "palette": ["#3E3E3E", "#6B6B6B", "#8B7355", "#A9A9A9", "#C0C0C0"],
        "description": "Desaturated grays and browns, dusty and worn.",
    },
}


def get_palette(genre: str) -> Dict:
    """Return the color palette for a given genre."""
    if genre not in SUPPORTED_GENRES:
        raise ValueError(f"Unsupported genre: {genre}. Supported: {sorted(SUPPORTED_GENRES)}")
    return PALETTES[genre]