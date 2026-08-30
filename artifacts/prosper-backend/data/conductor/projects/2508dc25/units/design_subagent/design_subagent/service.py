from .design_specs import get_design_spec, list_genres, DesignSpec

def get_design_spec_for_game(genre: str) -> DesignSpec:
    """Service function to retrieve design specs for a game."""
    # Additional validation or logging could be added here
    return get_design_spec(genre)

def get_available_genres() -> list:
    """Return available genres."""
    return list_genres()