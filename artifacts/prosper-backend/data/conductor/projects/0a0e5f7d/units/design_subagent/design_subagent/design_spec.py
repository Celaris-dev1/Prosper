"""Design specification aggregator for the design subagent."""

from .genre_palette import get_palette
from .typography import get_typography
from .asset_prompts import get_asset_prompts

# List of supported genres (must match the keys in the submodules)
SUPPORTED_GENRES = ["fantasy", "sci_fi", "cyberpunk", "post_apocalyptic", "steampunk"]

def get_design_spec(genre: str) -> dict:
    """Return the complete design specification for a given genre.

    Args:
        genre: The genre key (must be in SUPPORTED_GENRES).

    Returns:
        A dictionary with keys:
            - genre: the genre name
            - palette: color palette dict
            - typography: typography dict
            - asset_prompts: asset prompt templates dict

    Raises:
        ValueError: If the genre is not supported.
    """
    if genre not in SUPPORTED_GENRES:
        raise ValueError(f"Unsupported genre: {genre}. Supported genres: {SUPPORTED_GENRES}")

    return {
        "genre": genre,
        "palette": get_palette(genre),
        "typography": get_typography(genre),
        "asset_prompts": get_asset_prompts(genre),
    }

def list_genres() -> list:
    """Return the list of supported genres."""
    return SUPPORTED_GENRES.copy()