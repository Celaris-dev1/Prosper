from .models import Genre, ColorPalette, HudLayout, Typography, AssetPrompt, DesignSpec


class DesignService:
    """Service to generate design specifications based on genre."""

    def __init__(self):
        self._palette_generators = {
            Genre.NEON: self._neon_palette,
            Genre.CYBERPUNK: self._cyberpunk_palette,
            Genre.SPACE: self._space_palette,
            Genre.RETRO: self._retro_palette,
        }
        self._hud_generators = {
            Genre.NEON: self._neon_hud,
            Genre.CYBERPUNK: self._cyberpunk_hud,
            Genre.SPACE: self._space_hud,
            Genre.RETRO: self._retro_hud,
        }
        self._typography_generators = {
            Genre.NEON: self._neon_typography,
            Genre.CYBERPUNK: self._cyberpunk_typography,
            Genre.SPACE: self._space_typography,
            Genre.RETRO: self._retro_typography,
        }
        self._asset_prompt_generators = {
            Genre.NEON: self._neon_asset_prompts,
            Genre.CYBERPUNK: self._cyberpunk_asset_prompts,
            Genre.SPACE: self._space_asset_prompts,
            Genre.RETRO: self._retro_asset_prompts,
        }

    def generate_design(self, genre: Genre) -> DesignSpec:
        """Generate a full design spec for the given genre."""
        palette = self._palette_generators[genre]()
        hud = self._hud_generators[genre]()
        typography = self._typography_generators[genre]()
        asset_prompts = self._asset_prompt_generators[genre]()
        return DesignSpec(
            genre=genre,
            palette=palette,
            hud=hud,
            typography=typography,
            asset_prompts=asset_prompts,
        )

    # Palette generators
    def _neon_palette(self) -> ColorPalette:
        return ColorPalette(
            primary="#00FFFF",
            secondary="#FF00FF",
            accent="#FFFF00",
            background="#0A0A0A",
            text="#FFFFFF",
            danger="#FF0000",
            success="#00FF00",
            warning="#FFA500",
            extra=["#00FF00", "#FF00FF", "#00FFFF"],
        )

    def _cyberpunk_palette(self) -> ColorPalette:
        return ColorPalette(
            primary="#FF00FF",
            secondary="#00FFFF",
            accent="#FF6600",
            background="#1A0B2E",
            text="#E0E0E0",
            danger="#FF0033",
            success="#00FF99",
            warning="#FFCC00",
            extra=["#FF00FF", "#00FFFF", "#FF6600"],
        )

    def _space_palette(self) -> ColorPalette:
        return ColorPalette(
            primary="#4A90E2",
            secondary="#50E3C2",
            accent="#F5A623",
            background="#0B0C10",
            text="#FFFFFF",
            danger="#FF4C4C",
            success="#7ED321",
            warning="#F8E71C",
            extra=["#4A90E2", "#50E3C2", "#F5A623"],
        )

    def _retro_palette(self) -> ColorPalette:
        return ColorPalette(
            primary="#FF6B6B",
            secondary="#4ECDC4",
            accent="#FFE66D",
            background="#2C3E50",
            text="#FFFFFF",
            danger="#E74C3C",
            success="#2ECC71",
            warning="#F39C12",
            extra=["#FF6B6B", "#4ECDC4", "#FFE66D"],
        )

    # HUD generators
    def _neon_hud(self) -> HudLayout:
        return HudLayout(
            score_position=(0.02, 0.02),
            lives_position=(0.02, 0.08),
            health_position=(0.02, 0.14),
            weapon_position=(0.02, 0.20),
            minimap_position=(0.85, 0.02),
            font_size_scale=1.2,
        )

    def _cyberpunk_hud(self) -> HudLayout:
        return HudLayout(
            score_position=(0.05, 0.05),
            lives_position=(0.05, 0.12),
            health_position=(0.05, 0.19),
            weapon_position=(0.05, 0.26),
            minimap_position=(0.80, 0.05),
            font_size_scale=1.0,
        )

    def _space_hud(self) -> HudLayout:
        return HudLayout(
            score_position=(0.03, 0.03),
            lives_position=(0.03, 0.09),
            health_position=(0.03, 0.15),
            weapon_position=(0.03, 0.21),
            minimap_position=(0.88, 0.03),
            font_size_scale=0.9,
        )

    def _retro_hud(self) -> HudLayout:
        return HudLayout(
            score_position=(0.01, 0.01),
            lives_position=(0.01, 0.06),
            health_position=(0.01, 0.11),
            weapon_position=(0.01, 0.16),
            minimap_position=(0.90, 0.01),
            font_size_scale=1.1,
        )

    # Typography generators
    def _neon_typography(self) -> Typography:
        return Typography(
            font_family="Orbitron",
            base_size=16,
            heading_size=32,
            subheading_size=24,
            body_size=14,
            weight_normal="400",
            weight_bold="700",
        )

    def _cyberpunk_typography(self) -> Typography:
        return Typography(
            font_family="Rajdhani",
            base_size=18,
            heading_size=36,
            subheading_size=28,
            body_size=16,
            weight_normal="500",
            weight_bold="700",
        )

    def _space_typography(self) -> Typography:
        return Typography(
            font_family="Exo 2",
            base_size=14,
            heading_size=28,
            subheading_size=20,
            body_size=12,
            weight_normal="400",
            weight_bold="600",
        )

    def _retro_typography(self) -> Typography:
        return Typography(
            font_family="Press Start 2P",
            base_size=12,
            heading_size=24,
            subheading_size=18,
            body_size=10,
            weight_normal="400",
            weight_bold="700",
        )

    # Asset prompt generators
    def _neon_asset_prompts(self) -> AssetPrompt:
        return AssetPrompt(
            ship="A sleek neon spaceship with glowing cyan and magenta accents, dark background, high contrast, vector art",
            enemy="Aggressive neon enemy fighter with red and orange glow, sharp angles, dark background",
            background="Neon grid cityscape with glowing lines, dark sky, cyberpunk vibe",
            projectile="Glowing cyan energy bolt with trailing light",
            explosion="Neon explosion with cyan, magenta, and yellow particles",
            powerup="Glowing yellow power-up icon with lightning bolt",
        )

    def _cyberpunk_asset_prompts(self) -> AssetPrompt:
        return AssetPrompt(
            ship="Cyberpunk fighter with neon pink and cyan stripes, dark metallic body, futuristic",
            enemy="Cyberpunk drone with red and orange neon, aggressive design",
            background="Cyberpunk city with neon signs, rain, dark atmosphere",
            projectile="Pink plasma bolt with electric effect",
            explosion="Cyberpunk explosion with pink and cyan sparks",
            powerup="Orange glowing power-up with hexagon shape",
        )

    def _space_asset_prompts(self) -> AssetPrompt:
        return AssetPrompt(
            ship="Space fighter with blue and white colors, sleek design, stars in background",
            enemy="Alien spacecraft with green and purple glow, menacing",
            background="Deep space with stars, nebula, planets",
            projectile="Blue laser beam with white core",
            explosion="Space explosion with orange and yellow fire",
            powerup="Green glowing power-up with star shape",
        )

    def _retro_asset_prompts(self) -> AssetPrompt:
        return AssetPrompt(
            ship="Retro pixel art spaceship, 8-bit style, red and white",
            enemy="Retro pixel art enemy, green and black, blocky",
            background="Retro space with stars and grid, pixel art",
            projectile="Pixel bullet, yellow",
            explosion="Pixel explosion, orange and red",
            powerup="Pixel power-up, blue",
        )