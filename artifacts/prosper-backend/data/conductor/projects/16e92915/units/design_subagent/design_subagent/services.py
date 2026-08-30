"""Design service implementation.

Provides deterministic, genre-aware design tokens: color palettes, HUD layouts,
typography, and asset-generation prompts. The service is pure (no I/O) so it is
trivially testable and safe to call from any context.
"""

from typing import Dict, List

from .models import (
    AssetPrompt,
    ColorPalette,
    DesignSystem,
    Genre,
    HudLayout,
    HudMode,
    Typography,
    TypographyStyle,
)

# ---------------------------------------------------------------------------
# Static design token tables
# ---------------------------------------------------------------------------

PALETTES: Dict[Genre, ColorPalette] = {
    Genre.ARCADE: ColorPalette(
        name="arcade-bright",
        background="#1a1a2e",
        snake_head="#00ff87",
        snake_body="#00c853",
        food="#ff5252",
        powerup="#ffd740",
        obstacle="#546e7a",
        text_primary="#ffffff",
        text_secondary="#b0bec5",
        accent="#ffd740",
    ),
    Genre.NEON: ColorPalette(
        name="neon-night",
        background="#0d0221",
        snake_head="#00f0ff",
        snake_body="#00b8d4",
        food="#ff2bd6",
        powerup="#f9f871",
        obstacle="#3d3d5c",
        text_primary="#e0f7fa",
        text_secondary="#80deea",
        accent="#ff2bd6",
    ),
    Genre.RETRO: ColorPalette(
        name="retro-green",
        background="#0f380f",
        snake_head="#8bac0f",
        snake_body="#306230",
        food="#ffb703",
        powerup="#fb8500",
        obstacle="#1b4332",
        text_primary="#9bbc0f",
        text_secondary="#306230",
        accent="#ffb703",
    ),
    Genre.CYBER: ColorPalette(
        name="cyber-pulse",
        background="#0a0a1a",
        snake_head="#00e5ff",
        snake_body="#2979ff",
        food="#ff1744",
        powerup="#d500f9",
        obstacle="#263238",
        text_primary="#eceff1",
        text_secondary="#90a4ae",
        accent="#d500f9",
    ),
    Genre.FOREST: ColorPalette(
        name="forest-deep",
        background="#1b2a1b",
        snake_head="#a5d6a7",
        snake_body="#66bb6a",
        food="#ef5350",
        powerup="#ffca28",
        obstacle="#4e342e",
        text_primary="#e8f5e9",
        text_secondary="#a5d6a7",
        accent="#ffca28",
    ),
}

HUD_LAYOUTS: Dict[HudMode, HudLayout] = {
    HudMode.CLASSIC: HudLayout(
        mode="classic",
        score_position="top-left",
        high_score_position="top-right",
        lives_position="bottom-left",
        level_position="bottom-right",
        powerup_status_position="top-center",
        font_sizes={"score": 24, "high_score": 20, "lives": 18, "level": 18, "powerup": 16},
    ),
    HudMode.COMPACT: HudLayout(
        mode="compact",
        score_position="top-left",
        high_score_position="top-left",
        lives_position="top-right",
        level_position="top-right",
        powerup_status_position="top-center",
        font_sizes={"score": 20, "high_score": 16, "lives": 16, "level": 16, "powerup": 14},
    ),
    HudMode.FULL: HudLayout(
        mode="full",
        score_position="top-left",
        high_score_position="top-right",
        lives_position="bottom-left",
        level_position="top-center",
        powerup_status_position="bottom-right",
        font_sizes={"score": 28, "high_score": 24, "lives": 20, "level": 22, "powerup": 18},
    ),
}

TYPOGRAPHIES: Dict[TypographyStyle, Typography] = {
    TypographyStyle.RETRO: Typography(
        style="retro",
        font_family="'Press Start 2P', monospace",
        title_size=48,
        hud_size=20,
        body_size=16,
        title_color="#ffd740",
        body_color="#ffffff",
    ),
    TypographyStyle.MODERN: Typography(
        style="modern",
        font_family="'Orbitron', sans-serif",
        title_size=56,
        hud_size=22,
        body_size=18,
        title_color="#00e5ff",
        body_color="#eceff1",
    ),
    TypographyStyle.PIXEL: Typography(
        style="pixel",
        font_family="'VT323', monospace",
        title_size=64,
        hud_size=24,
        body_size=20,
        title_color="#9bbc0f",
        body_color="#e0f7fa",
    ),
}

_ASSET_PROMPTS: Dict[str, List[AssetPrompt]] = {
    "snake": [
        AssetPrompt(
            prompt_id="snake-head",
            category="sprite",
            prompt_text=(
                "Pixel art snake head facing right, 16x16, glossy scales, "
                "friendly expression, transparent background, high contrast outline."
            ),
            style_tags=["pixel-art", "16x16", "transparent"],
        ),
        AssetPrompt(
            prompt_id="snake-body",
            category="sprite",
            prompt_text=(
                "Pixel art snake body segment, 16x16, matching head palette, "
                "smooth gradient scales, transparent background."
            ),
            style_tags=["pixel-art", "16x16", "transparent"],
        ),
        AssetPrompt(
            prompt_id="food-apple",
            category="sprite",
            prompt_text=(
                "Pixel art red apple with a single leaf, 16x16, glossy highlight, "
                "transparent background, arcade style."
            ),
            style_tags=["pixel-art", "16x16", "arcade"],
        ),
        AssetPrompt(
            prompt_id="powerup-shield",
            category="sprite",
            prompt_text=(
                "Pixel art golden shield icon, 16x16, glowing edge, transparent "
                "background, arcade power-up style."
            ),
            style_tags=["pixel-art", "16x16", "glow"],
        ),
        AssetPrompt(
            prompt_id="obstacle-wall",
            category="tile",
            prompt_text=(
                "Pixel art stone wall tile, 16x16, seamless, dark with subtle "
                "cracks, arcade maze style."
            ),
            style_tags=["pixel-art", "16x16", "seamless"],
        ),
        AssetPrompt(
            prompt_id="background-grid",
            category="tile",
            prompt_text=(
                "Subtle dark grid background tile, 16x16, faint lines, low "
                "contrast so gameplay sprites pop."
            ),
            style_tags=["pixel-art", "16x16", "subtle"],
        ),
        AssetPrompt(
            prompt_id="sfx-eat",
            category="sound",
            prompt_text=(
                "Short retro 8-bit 'pop' sound effect, 0.1s, cheerful, "
                "square-wave synth, no reverb."
            ),
            style_tags=["8-bit", "sfx", "short"],
        ),
        AssetPrompt(
            prompt_id="sfx-powerup",
            category="sound",
            prompt_text=(
                "Rising two-note chime, 0.4s, bright triangle wave, arcade "
                "power-up pickup, no reverb."
            ),
            style_tags=["8-bit", "sfx", "chime"],
        ),
        AssetPrompt(
            prompt_id="sfx-gameover",
            category="sound",
            prompt_text=(
                "Descending three-note 'wah-wah-wah' 8-bit jingle, 0.8s, "
                "sawtooth wave, comedic but not harsh."
            ),
            style_tags=["8-bit", "sfx", "jingle"],
        ),
    ],
    "neon": [
        AssetPrompt(
            prompt_id="snake-head",
            category="sprite",
            prompt_text=(
                "Neon glowing snake head, 16x16, cyan outline with magenta "
                "core, dark background, cyberpunk arcade style."
            ),
            style_tags=["neon", "16x16", "cyberpunk"],
        ),
        AssetPrompt(
            prompt_id="snake-body",
            category="sprite",
            prompt_text=(
                "Neon glowing snake body segment, 16x16, cyan-to-blue gradient, "
                "dark background, cyberpunk arcade style."
            ),
            style_tags=["neon", "16x16", "cyberpunk"],
        ),
        AssetPrompt(
            prompt_id="food-energy",
            category="sprite",
            prompt_text=(
                "Glowing magenta energy orb, 16x16, pulsing core, dark "
                "background, cyberpunk arcade style."
            ),
            style_tags=["neon", "16x16", "glow"],
        ),
        AssetPrompt(
            prompt_id="powerup-shield",
            category="sprite",
            prompt_text=(
                "Holographic golden shield, 16x16, translucent with bright "
                "edge, dark background, cyberpunk arcade style."
            ),
            style_tags=["neon", "16x16", "holographic"],
        ),
        AssetPrompt(
            prompt_id="obstacle-wall",
            category="tile",
            prompt_text=(
                "Dark metal wall tile with neon cyan trim, 16x16, seamless, "
                "cyberpunk arcade style."
            ),
            style_tags=["neon", "16x16", "seamless"],
        ),
        AssetPrompt(
            prompt_id="background-grid",
            category="tile",
            prompt_text=(
                "Faint neon grid on near-black background, 16x16, subtle cyan "
                "lines, cyberpunk arcade style."
            ),
            style_tags=["neon", "16x16", "subtle"],
        ),
        AssetPrompt(
            prompt_id="sfx-eat",
            category="sound",
            prompt_text=(
                "Short digital 'blip' sound, 0.08s, sine wave with quick "
                "decay, clean and bright."
            ),
            style_tags=["digital", "sfx", "short"],
        ),
        AssetPrompt(
            prompt_id="sfx-powerup",
            category="sound",
            prompt_text=(
                "Rising arpeggio of three notes, 0.5s, FM synth, futuristic "
                "power-up pickup."
            ),
            style_tags=["digital", "sfx", "arpeggio"],
        ),
        AssetPrompt(
            prompt_id="sfx-gameover",
            category="sound",
            prompt_text=(
                "Low descending sweep, 0.7s, sawtooth with filter closing, "
                "dramatic but short."
            ),
            style_tags=["digital", "sfx", "sweep"],
        ),
    ],
}


class DesignService:
    """Provides design tokens for the game.

    All methods are deterministic and raise ``KeyError`` for unknown inputs;
    callers should validate against the enum types before calling.
    """

    def get_palette(self, genre: Genre) -> ColorPalette:
        """Return the color palette for a genre."""
        try:
            return PALETTES[genre]
        except KeyError:
            raise KeyError(f"Unknown genre: {genre!r}")

    def get_hud_layout(self, mode: HudMode) -> HudLayout:
        """Return the HUD layout for a mode."""
        try:
            return HUD_LAYOUTS[mode]
        except KeyError:
            raise KeyError(f"Unknown HUD mode: {mode!r}")

    def get_typography(self, style: TypographyStyle) -> Typography:
        """Return the typography tokens for a style."""
        try:
            return TYPOGRAPHIES[style]
        except KeyError:
            raise KeyError(f"Unknown typography style: {style!r}")

    def get_asset_prompts(self, theme: str) -> List[AssetPrompt]:
        """Return asset-generation prompts for a theme.

        The theme is matched case-insensitively. Unknown themes fall back to
        the default ``"snake"`` theme so downstream generators always have
        prompts to work with.
        """
        key = theme.strip().lower()
        if key not in _ASSET_PROMPTS:
            key = "snake"
        return _ASSET_PROMPTS[key]

    def build_design_system(
        self,
        genre: Genre,
        mode: HudMode,
        style: TypographyStyle,
        theme: str,
    ) -> DesignSystem:
        """Assemble a complete :class:`DesignSystem` from its parts."""
        return DesignSystem(
            palette=self.get_palette(genre),
            hud_layout=self.get_hud_layout(mode),
            typography=self.get_typography(style),
            asset_prompts=self.get_asset_prompts(theme),
        )


# Module-level singleton for convenience.
design_service = DesignService()