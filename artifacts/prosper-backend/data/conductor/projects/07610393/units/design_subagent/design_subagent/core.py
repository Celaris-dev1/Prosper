"""Core DesignSubagent class."""

from .data import get_genre_data


class DesignSubagent:
    """Provides genre-aware design specifications."""

    def __init__(self, genre: str = "fantasy"):
        self.genre = genre
        self._data = get_genre_data(genre)

    def set_genre(self, genre: str) -> None:
        """Change the active genre."""
        self.genre = genre
        self._data = get_genre_data(genre)

    def get_palette(self) -> dict:
        """Return color palette for the current genre."""
        return self._data["palette"]

    def get_hud_layout(self) -> dict:
        """Return HUD layout for the current genre."""
        return self._data["hud"]

    def get_typography(self) -> dict:
        """Return typography settings for the current genre."""
        return self._data["typography"]

    def get_asset_prompts(self) -> dict:
        """Return asset generation prompts for the current genre."""
        return self._data["asset_prompts"]

    def get_all(self) -> dict:
        """Return all design specifications for the current genre."""
        return {
            "genre": self.genre,
            "palette": self.get_palette(),
            "hud": self.get_hud_layout(),
            "typography": self.get_typography(),
            "asset_prompts": self.get_asset_prompts(),
        }

    @staticmethod
    def list_genres() -> list:
        """Return list of supported genre names."""
        from .data import GENRES
        return list(GENRES.keys())