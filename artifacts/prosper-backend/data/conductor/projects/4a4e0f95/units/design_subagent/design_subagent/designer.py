"""Design Subagent service class."""

from typing import Dict, Tuple

from .generators import generate_design_spec, GENRES

class DesignSubagent:
    """Provides genre-aware design specifications for the game."""

    def __init__(self):
        self.supported_genres = GENRES

    def generate_design(self, genre: str, screen_size: Tuple[int, int]) -> Dict[str, object]:
        """
        Generate a design specification for a given genre and screen size.

        Args:
            genre: The game genre (e.g., 'fantasy', 'sci-fi').
            screen_size: A tuple (width, height) in pixels.

        Returns:
            A dictionary containing palette, typography, HUD layout, and asset prompts.

        Raises:
            ValueError: If genre is unsupported or screen_size is invalid.
        """
        # Input validation
        if genre not in self.supported_genres:
            raise ValueError(f"Unsupported genre: {genre}. Supported genres: {', '.join(self.supported_genres)}")
        if not isinstance(screen_size, tuple) or len(screen_size) != 2:
            raise ValueError("screen_size must be a tuple of (width, height)")
        width, height = screen_size
        if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
            raise ValueError("screen_size must contain positive integers")

        return generate_design_spec(genre, screen_size)