from typing import Dict
from .specs import DesignSpec, DESIGN_SPECS, get_all_genres

class DesignServiceError(ValueError):
    """Raised when an invalid genre is requested."""

def get_design_spec(genre: str) -> DesignSpec:
    """
    Return the design specification for the given genre.

    Args:
        genre: The genre name (case-insensitive).

    Returns:
        DesignSpec: The design specification.

    Raises:
        DesignServiceError: If the genre is not supported.
    """
    if not isinstance(genre, str) or not genre.strip():
        raise DesignServiceError("Genre must be a non-empty string.")
    normalized = genre.strip().lower()
    spec = DESIGN_SPECS.get(normalized)
    if spec is None:
        raise DesignServiceError(
            f"Unsupported genre: '{genre}'. Available genres: {', '.join(get_all_genres())}"
        )
    return spec

def get_all_design_specs() -> Dict[str, DesignSpec]:
    """Return a copy of all design specs keyed by genre."""
    return dict(DESIGN_SPECS)