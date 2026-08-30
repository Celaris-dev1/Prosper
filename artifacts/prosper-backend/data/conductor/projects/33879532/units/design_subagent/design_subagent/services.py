from typing import List
from .models import ColorPalette, HUDLayout, Typography, AssetPrompt, DesignSpec

class DesignSubagent:
    """Provides genre-aware design specifications for game development."""

    _GENRES = {
        "arcade": {
            "palette": ColorPalette(
                primary="#FF6B35",
                secondary="#FFD166",
                accent="#06D6A0",
                background="#1A1A2E",
                text="#FFFFFF",
                ui="#4ECDC4"
            ),
            "hud": HUDLayout(
                score_position="top-left",
                lives_position="top-right",
                timer_position="top-center",
                font_size=24,
                padding=10
            ),
            "typography": Typography(
                font_family="'Press Start 2P', cursive",
                font_size=16,
                font_weight="bold",
                color="#FFFFFF"
            ),
            "asset_prompts": AssetPrompt(
                background="Neon city skyline with retro synthwave vibes",
                player="Pixel art spaceship with glowing thrusters",
                enemy="Alien saucer with blinking lights",
                collectible="Golden coin with sparkle effect",
                obstacle="Asteroid with rocky texture"
            )
        },
        "puzzle": {
            "palette": ColorPalette(
                primary="#2D6A4F",
                secondary="#40916C",
                accent="#FFB703",
                background="#F1FAEE",
                text="#1D3557",
                ui="#E63946"
            ),
            "hud": HUDLayout(
                score_position="top-right",
                lives_position="bottom-left",
                timer_position="top-center",
                font_size=20,
                padding=8
            ),
            "typography": Typography(
                font_family="'Roboto', sans-serif",
                font_size=18,
                font_weight="normal",
                color="#1D3557"
            ),
            "asset_prompts": AssetPrompt(
                background="Soft pastel gradient with geometric shapes",
                player="Cute rounded square with smiling face",
                enemy="Spiky polygon with angry eyes",
                collectible="Shiny gem with rainbow reflection",
                obstacle="Blocky wall with cracks"
            )
        },
        "rpg": {
            "palette": ColorPalette(
                primary="#3E2723",
                secondary="#5D4037",
                accent="#FFC107",
                background="#212121",
                text="#F5F5F5",
                ui="#8D6E63"
            ),
            "hud": HUDLayout(
                score_position="bottom-right",
                lives_position="top-left",
                timer_position="top-right",
                font_size=22,
                padding=12
            ),
            "typography": Typography(
                font_family="'Cinzel', serif",
                font_size=20,
                font_weight="bold",
                color="#F5F5F5"
            ),
            "asset_prompts": AssetPrompt(
                background="Fantasy landscape with mountains and castle",
                player="Knight with shining armor and sword",
                enemy="Dragon with fiery breath",
                collectible="Magic potion bottle",
                obstacle="Stone wall with moss"
            )
        },
        "platformer": {
            "palette": ColorPalette(
                primary="#00A8E8",
                secondary="#007EA7",
                accent="#FFD700",
                background="#00171F",
                text="#FFFFFF",
                ui="#F4A261"
            ),
            "hud": HUDLayout(
                score_position="top-left",
                lives_position="top-right",
                timer_position="top-center",
                font_size=18,
                padding=6
            ),
            "typography": Typography(
                font_family="'Montserrat', sans-serif",
                font_size=16,
                font_weight="bold",
                color="#FFFFFF"
            ),
            "asset_prompts": AssetPrompt(
                background="Bright cartoon sky with clouds and hills",
                player="Cute animal character with big eyes",
                enemy="Spiky turtle with angry face",
                collectible="Golden star with sparkle",
                obstacle="Moving platform with gears"
            )
        },
        "shooter": {
            "palette": ColorPalette(
                primary="#D90429",
                secondary="#EF233C",
                accent="#2B2D42",
                background="#1A1A1A",
                text="#EDF2F4",
                ui="#8D99AE"
            ),
            "hud": HUDLayout(
                score_position="top-right",
                lives_position="bottom-left",
                timer_position="top-center",
                font_size=26,
                padding=14
            ),
            "typography": Typography(
                font_family="'Orbitron', sans-serif",
                font_size=22,
                font_weight="bold",
                color="#EDF2F4"
            ),
            "asset_prompts": AssetPrompt(
                background="Dark space with stars and nebula",
                player="Futuristic fighter jet with laser cannons",
                enemy="Alien drone with red eyes",
                collectible="Energy cell with glow",
                obstacle="Asteroid field with debris"
            )
        }
    }

    _DEFAULT_GENRE = "arcade"

    def __init__(self):
        self._genres = self._GENRES

    def get_supported_genres(self) -> List[str]:
        """Return list of supported genres."""
        return list(self._genres.keys())

    def generate_design(self, genre: str) -> DesignSpec:
        """Generate a DesignSpec for the given genre.

        Args:
            genre: The game genre (e.g., 'arcade', 'puzzle').

        Returns:
            DesignSpec with palette, HUD, typography, and asset prompts.

        Raises:
            ValueError: If genre is not supported.
        """
        if not isinstance(genre, str) or not genre.strip():
            raise ValueError("Genre must be a non-empty string")
        genre = genre.strip().lower()
        if genre not in self._genres:
            raise ValueError(f"Unsupported genre: {genre}. Supported genres: {', '.join(self.get_supported_genres())}")
        data = self._genres[genre]
        return DesignSpec(
            genre=genre,
            palette=data["palette"],
            hud=data["hud"],
            typography=data["typography"],
            asset_prompts=data["asset_prompts"]
        )

    def generate_color_palette(self, genre: str) -> ColorPalette:
        """Return only the color palette for a genre."""
        return self.generate_design(genre).palette

    def generate_hud_layout(self, genre: str) -> HUDLayout:
        """Return only the HUD layout for a genre."""
        return self.generate_design(genre).hud

    def generate_typography(self, genre: str) -> Typography:
        """Return only the typography for a genre."""
        return self.generate_design(genre).typography

    def generate_asset_prompts(self, genre: str) -> AssetPrompt:
        """Return only the asset prompts for a genre."""
        return self.generate_design(genre).asset_prompts