"""Business logic for generating design configurations."""

from typing import List

from .models import AssetPrompt, ColorPalette, DesignConfig, HUDLayout, Typography


class DesignService:
    """Generates genre-aware design configurations."""

    def __init__(self) -> None:
        self._genre_handlers = {
            "space shooter": self._generate_space_shooter,
        }

    def generate(self, genre: str) -> DesignConfig:
        """Generate a design config for the given genre."""
        normalized = genre.strip().lower()
        handler = self._genre_handlers.get(normalized)
        if handler is None:
            raise ValueError(f"Unsupported genre: {genre}")
        return handler()

    def _generate_space_shooter(self) -> DesignConfig:
        """Design config tailored for a space shooter."""
        palette = ColorPalette(
            primary="#00e5ff",      # cyan for player ship
            secondary="#ff5252",    # red for enemies
            accent="#ffd740",       # amber for power-ups
            background="#0a0a1a",   # deep space navy
            foreground="#ffffff",   # white text
            danger="#ff1744",       # bright red for low health
        )

        typography = Typography(
            font_family="'Orbitron', 'Arial', sans-serif",
            heading_size=32,
            body_size=18,
            small_size=12,
        )

        hud_layout = HUDLayout(
            score_position=(0.05, 0.05),
            health_position=(0.05, 0.12),
            wave_position=(0.95, 0.05),
            pause_position=(0.95, 0.95),
        )

        asset_prompts = [
            AssetPrompt(
                name="player_ship",
                prompt="A sleek, futuristic spaceship with cyan glow, side view, detailed, high contrast",
                style="vector art",
                dimensions=(64, 64),
            ),
            AssetPrompt(
                name="enemy_ship",
                prompt="A menacing alien fighter with red accents, side view, sharp angles",
                style="vector art",
                dimensions=(48, 48),
            ),
            AssetPrompt(
                name="asteroid",
                prompt="A rugged, irregular asteroid with craters, gray and brown tones",
                style="pixel art",
                dimensions=(32, 32),
            ),
            AssetPrompt(
                name="powerup",
                prompt="A glowing amber energy orb with a lightning bolt symbol",
                style="pixel art",
                dimensions=(24, 24),
            ),
            AssetPrompt(
                name="background_stars",
                prompt="A deep space background with scattered stars and subtle nebula clouds",
                style="digital painting",
                dimensions=(800, 600),
            ),
        ]

        return DesignConfig(
            genre="space shooter",
            palette=palette,
            typography=typography,
            hud_layout=hud_layout,
            asset_prompts=asset_prompts,
            metadata={"theme": "neon space", "difficulty": "arcade"},
        )