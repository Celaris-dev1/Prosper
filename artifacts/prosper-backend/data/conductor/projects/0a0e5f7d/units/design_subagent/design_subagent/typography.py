"""Genre-aware typography settings for the design subagent."""

# Define typography for each genre.
# Each entry contains:
# - font_family: CSS font stack
# - base_size: base font size in px
# - scale: modular scale ratio for headings
# - weights: dict of weight names to numeric values
# - line_height: base line height

GENRE_TYPOGRAPHY = {
    "fantasy": {
        "font_family": "'Cinzel', 'Times New Roman', serif",
        "base_size": 16,
        "scale": 1.25,
        "weights": {"regular": 400, "bold": 700, "black": 900},
        "line_height": 1.5,
    },
    "sci_fi": {
        "font_family": "'Orbitron', 'Arial', sans-serif",
        "base_size": 16,
        "scale": 1.2,
        "weights": {"regular": 400, "medium": 500, "bold": 700},
        "line_height": 1.4,
    },
    "cyberpunk": {
        "font_family": "'Share Tech Mono', 'Courier New', monospace",
        "base_size": 14,
        "scale": 1.3,
        "weights": {"regular": 400, "bold": 700},
        "line_height": 1.6,
    },
    "post_apocalyptic": {
        "font_family": "'Special Elite', 'Courier New', monospace",
        "base_size": 15,
        "scale": 1.2,
        "weights": {"regular": 400, "bold": 700},
        "line_height": 1.5,
    },
    "steampunk": {
        "font_family": "'IM Fell English', 'Georgia', serif",
        "base_size": 17,
        "scale": 1.25,
        "weights": {"regular": 400, "bold": 700},
        "line_height": 1.5,
    },
}

def get_typography(genre: str) -> dict:
    """Return typography settings for a given genre.

    Args:
        genre: The genre key.

    Returns:
        A dictionary of typography settings.

    Raises:
        KeyError: If the genre is not supported.
    """
    if genre not in GENRE_TYPOGRAPHY:
        raise KeyError(f"Unsupported genre: {genre}. Supported genres: {list(GENRE_TYPOGRAPHY.keys())}")
    return GENRE_TYPOGRAPHY[genre]