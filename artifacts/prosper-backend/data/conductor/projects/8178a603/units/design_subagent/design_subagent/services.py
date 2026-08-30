from .models import ColorPalette, Typography, HUDLayout, AssetPrompts, DesignSpec

class DesignService:
    """Generates design specifications for game genres."""

    _GENRE_PALETTES = {
        "fruit_catch": ColorPalette(
            background="#87CEEB",
            primary="#FFA500",
            secondary="#32CD32",
            accent="#FFD700",
            text="#FFFFFF",
            danger="#FF0000"
        ),
        "space_shooter": ColorPalette(
            background="#000000",
            primary="#00FF00",
            secondary="#00BFFF",
            accent="#FF00FF",
            text="#FFFFFF",
            danger="#FF0000"
        ),
    }

    _GENRE_TYPOGRAPHY = {
        "fruit_catch": Typography(
            font_family="'Comic Sans MS', cursive, sans-serif",
            title_size=48,
            subtitle_size=32,
            body_size=20,
            hud_size=24
        ),
        "space_shooter": Typography(
            font_family="'Orbitron', sans-serif",
            title_size=40,
            subtitle_size=28,
            body_size=18,
            hud_size=22
        ),
    }

    _GENRE_HUD = {
        "fruit_catch": HUDLayout(
            score_position=(0.05, 0.05),
            lives_position=(0.95, 0.05),
            timer_position=(0.5, 0.05),
            banner_position=(0.5, 0.5)
        ),
        "space_shooter": HUDLayout(
            score_position=(0.05, 0.05),
            lives_position=(0.95, 0.05),
            timer_position=(0.5, 0.05),
            banner_position=(0.5, 0.5)
        ),
    }

    _GENRE_ASSETS = {
        "fruit_catch": AssetPrompts(
            basket="A woven wicker basket, side view, cartoon style, bright colors",
            fruit="Assorted fruits (apple, banana, cherry) falling, cartoon style, vibrant",
            bomb="A black bomb with a lit fuse, cartoon style, warning colors",
            background="A sunny meadow with trees, cartoon style, bright blue sky"
        ),
        "space_shooter": AssetPrompts(
            basket="A spaceship with a cargo bay, side view, sci-fi style",
            fruit="Asteroids and crystals, glowing, sci-fi style",
            bomb="A missile with red warhead, sci-fi style",
            background="Deep space with stars and nebula, sci-fi style"
        ),
    }

    def generate_design(self, genre: str) -> DesignSpec:
        """Generate a design spec for the given genre."""
        if not genre or not isinstance(genre, str):
            raise ValueError("Genre must be a non-empty string")
        genre = genre.strip().lower()
        if genre not in self._GENRE_PALETTES:
            raise ValueError(
                f"Unsupported genre: {genre}. Supported: {list(self._GENRE_PALETTES.keys())}"
            )
        return DesignSpec(
            genre=genre,
            palette=self._GENRE_PALETTES[genre],
            typography=self._GENRE_TYPOGRAPHY[genre],
            hud_layout=self._GENRE_HUD[genre],
            asset_prompts=self._GENRE_ASSETS[genre]
        )