"""Design service providing genre-aware design specifications."""

from __future__ import annotations

from typing import Dict, List

from .models import AssetPrompt, ColorPalette, DesignSpec, HUDLayout, Typography


class DesignService:
    """Service that returns design specifications for game genres."""

    # Default design for unknown genres (fallback)
    _DEFAULT_SPEC = DesignSpec(
        genre="default",
        palette=ColorPalette(
            primary="#4CAF50",
            secondary="#8BC34A",
            accent="#FFC107",
            background="#1B5E20",
            text="#FFFFFF",
        ),
        hud=HUDLayout(
            score_position="top-left",
            lives_position="top-right",
            timer_position="top-center",
            font_size=24,
            padding=10,
        ),
        typography=Typography(
            font_family="Arial, sans-serif",
            title_size=48,
            body_size=18,
            button_size=20,
        ),
        asset_prompts=[
            AssetPrompt("background", "Dark green grid background with subtle texture"),
            AssetPrompt("snake_head", "Stylized snake head, bright green with red eyes"),
            AssetPrompt("food", "Red apple with a glossy finish"),
        ],
    )

    # Genre-specific overrides
    _GENRE_SPECS: Dict[str, DesignSpec] = {
        "snake": DesignSpec(
            genre="snake",
            palette=ColorPalette(
                primary="#00E676",
                secondary="#00C853",
                accent="#FF1744",
                background="#0D1B2A",
                text="#E0E0E0",
            ),
            hud=HUDLayout(
                score_position="top-left",
                lives_position="top-right",
                timer_position="top-center",
                font_size=28,
                padding=12,
            ),
            typography=Typography(
                font_family="'Press Start 2P', monospace",
                title_size=56,
                body_size=20,
                button_size=24,
            ),
            asset_prompts=[
                AssetPrompt("background", "Dark navy grid with neon green lines"),
                AssetPrompt("snake_head", "Pixel-art snake head, neon green with red tongue"),
                AssetPrompt("food", "Glowing red orb with a pulsing effect"),
                AssetPrompt("obstacle", "Gray stone block with cracks"),
            ],
        ),
        "arcade": DesignSpec(
            genre="arcade",
            palette=ColorPalette(
                primary="#FF6F00",
                secondary="#FFB300",
                accent="#00E5FF",
                background="#1A1A2E",
                text="#F5F5F5",
            ),
            hud=HUDLayout(
                score_position="top-left",
                lives_position="top-right",
                timer_position="top-center",
                font_size=26,
                padding=10,
            ),
            typography=Typography(
                font_family="'Orbitron', sans-serif",
                title_size=52,
                body_size=18,
                button_size=22,
            ),
            asset_prompts=[
                AssetPrompt("background", "Retro arcade floor with neon lights"),
                AssetPrompt("player", "Spaceship with glowing thrusters"),
                AssetPrompt("enemy", "Alien invader with blinking eyes"),
                AssetPrompt("powerup", "Shining star with rainbow trail"),
            ],
        ),
    }

    def get_design_spec(self, genre: str) -> DesignSpec:
        """Return the design specification for the given genre.

        Args:
            genre: The game genre (e.g., "snake", "arcade").

        Returns:
            DesignSpec: The design specification.

        Raises:
            ValueError: If genre is empty or not a string.
        """
        if not isinstance(genre, str) or not genre.strip():
            raise ValueError("genre must be a non-empty string")

        normalized = genre.strip().lower()
        return self._GENRE_SPECS.get(normalized, self._DEFAULT_SPEC)

    def get_color_palette(self, genre: str) -> ColorPalette:
        """Return the color palette for a genre."""
        return self.get_design_spec(genre).palette

    def get_hud_layout(self, genre: str) -> HUDLayout:
        """Return the HUD layout for a genre."""
        return self.get_design_spec(genre).hud

    def get_typography(self, genre: str) -> Typography:
        """Return the typography for a genre."""
        return self.get_design_spec(genre).typography

    def get_asset_prompts(self, genre: str) -> List[AssetPrompt]:
        """Return the asset prompts for a genre."""
        return self.get_design_spec(genre).asset_prompts