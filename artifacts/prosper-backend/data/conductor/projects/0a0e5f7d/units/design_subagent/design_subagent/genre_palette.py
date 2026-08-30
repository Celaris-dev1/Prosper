"""Genre-aware color palettes for the design subagent."""

# Define palettes for each supported genre.
# Each palette contains:
# - primary: main brand color
# - secondary: supporting color
# - accent: highlight color
# - background: UI background
# - surface: card/panel background
# - text: primary text color
# - text_muted: secondary text color
# - border: border color

GENRE_PALETTES = {
    "fantasy": {
        "primary": "#7B2D8E",
        "secondary": "#4A1D6E",
        "accent": "#F2C14E",
        "background": "#1A0F2E",
        "surface": "#2D1B4E",
        "text": "#F5E6FF",
        "text_muted": "#B8A0C8",
        "border": "#5A3A7A",
    },
    "sci_fi": {
        "primary": "#00E5FF",
        "secondary": "#007BFF",
        "accent": "#FF6D00",
        "background": "#0B0F19",
        "surface": "#1A2332",
        "text": "#E0F7FA",
        "text_muted": "#90A4AE",
        "border": "#263238",
    },
    "cyberpunk": {
        "primary": "#FF00FF",
        "secondary": "#00FFFF",
        "accent": "#FFFF00",
        "background": "#0D0221",
        "surface": "#1A0B2E",
        "text": "#F0F0FF",
        "text_muted": "#B0B0D0",
        "border": "#FF00FF",
    },
    "post_apocalyptic": {
        "primary": "#8B5A2B",
        "secondary": "#5C4033",
        "accent": "#FF4500",
        "background": "#2B1B0E",
        "surface": "#3E2A1A",
        "text": "#F5DEB3",
        "text_muted": "#A0522D",
        "border": "#6B4226",
    },
    "steampunk": {
        "primary": "#B87333",
        "secondary": "#8B4513",
        "accent": "#D4AF37",
        "background": "#1E1A17",
        "surface": "#2E2720",
        "text": "#F5E6CC",
        "text_muted": "#A89F91",
        "border": "#6B4F35",
    },
}

def get_palette(genre: str) -> dict:
    """Return the color palette for a given genre.

    Args:
        genre: The genre key (e.g., 'fantasy', 'sci_fi').

    Returns:
        A dictionary of color hex codes.

    Raises:
        KeyError: If the genre is not supported.
    """
    if genre not in GENRE_PALETTES:
        raise KeyError(f"Unsupported genre: {genre}. Supported genres: {list(GENRE_PALETTES.keys())}")
    return GENRE_PALETTES[genre]