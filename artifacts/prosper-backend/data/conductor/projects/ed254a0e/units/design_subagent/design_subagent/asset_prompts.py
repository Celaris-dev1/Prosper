"""Asset prompt generation for design subagent.

Provides genre-aware prompts for generating game assets (backgrounds,
sprites, UI elements) via text-to-image or asset pipelines.
"""

from typing import List, Dict

# Asset prompt templates per genre
_ASSET_PROMPTS: Dict[str, List[str]] = {
    "space": [
        "Deep space background with stars and a distant nebula, dark blue and cyan tones",
        "Cute cartoon satellite with solar panels, glossy finish, bright cyan accents",
        "Asteroid with rocky texture, gray and brown, slightly menacing but cartoonish",
        "HUD icon for score display, futuristic font, cyan glow",
        "Pause button icon, simple geometric shape, white on transparent",
    ],
    "arcade": [
        "Neon arcade background with grid lines and glowing edges, purple and pink",
        "Pixel-art satellite sprite, 16-bit style, red and yellow highlights",
        "Pixel-art asteroid, chunky and angular, dark gray with red cracks",
        "Score display font, bold pixel style, yellow on dark background",
        "Pause icon, two vertical bars, neon pink",
    ],
    "retro": [
        "Retro space background with stars and a planet, warm orange and brown",
        "Retro-futuristic satellite, chrome and brass, vintage sci-fi look",
        "Asteroid with craters, sepia and brown tones, hand-drawn feel",
        "Score display in retro font, amber on black",
        "Pause icon, simple square with two lines, beige",
    ],
}

_DEFAULT_GENRE = "space"


def get_asset_prompts(genre: str = _DEFAULT_GENRE) -> List[str]:
    """Return a list of asset prompts for the given genre."""
    if not isinstance(genre, str):
        raise TypeError("genre must be a string")
    genre = genre.lower().strip()
    if genre not in _ASSET_PROMPTS:
        raise ValueError(f"Unknown genre '{genre}'. Available: {list(_ASSET_PROMPTS.keys())}")
    return _ASSET_PROMPTS[genre]