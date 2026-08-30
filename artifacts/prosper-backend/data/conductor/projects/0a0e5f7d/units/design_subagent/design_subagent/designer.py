"""DesignSubagent service - generates genre-aware design specifications."""

from typing import Dict, List

from .models import AssetPrompt, ColorPalette, DesignSpec, HudLayout, Typography


class DesignSubagent:
    """Generates design specs for supported game genres."""

    # Supported genres and their design data.
    # This is intentionally static; in a production system it could be loaded
    # from a config file or database, but for this unit we keep it in code.
    _GENRE_DESIGNS: Dict[str, Dict] = {
        "fantasy": {
            "palette": ColorPalette(
                primary="#7B2D8E",
                secondary="#C9A227",
                accent="#E8D5B7",
                background="#1A1A2E",
                text="#F5F5F5",
                ui_highlight="#FFD700",
            ),
            "typography": Typography(
                font_family="Cinzel, serif",
                heading_size=32,
                body_size=16,
                caption_size=12,
                letter_spacing=0.5,
            ),
            "hud_layout": HudLayout(
                minimap_position="top-right",
                health_bar_position="bottom-left",
                inventory_position="bottom-right",
                quest_log_position="top-left",
                chat_position="bottom-center",
                element_spacing=12,
            ),
            "asset_prompts": [
                AssetPrompt(
                    asset_type="character",
                    description="Hero with ornate armor and glowing runes",
                    style_tags=["fantasy", "epic", "detailed"],
                ),
                AssetPrompt(
                    asset_type="environment",
                    description="Mystical forest with ancient ruins and floating lights",
                    style_tags=["fantasy", "magical", "vibrant"],
                ),
                AssetPrompt(
                    asset_type="ui_icon",
                    description="Potion bottle with swirling liquid",
                    style_tags=["fantasy", "potion", "glowing"],
                ),
            ],
        },
        "sci-fi": {
            "palette": ColorPalette(
                primary="#00E5FF",
                secondary="#FF4081",
                accent="#B0BEC5",
                background="#0D1117",
                text="#E0E0E0",
                ui_highlight="#00FF9D",
            ),
            "typography": Typography(
                font_family="Orbitron, sans-serif",
                heading_size=28,
                body_size=14,
                caption_size=10,
                letter_spacing=1.0,
            ),
            "hud_layout": HudLayout(
                minimap_position="top-left",
                health_bar_position="bottom-center",
                inventory_position="bottom-right",
                quest_log_position="top-right",
                chat_position="bottom-left",
                element_spacing=8,
            ),
            "asset_prompts": [
                AssetPrompt(
                    asset_type="character",
                    description="Space marine with sleek exosuit and energy shield",
                    style_tags=["sci-fi", "futuristic", "clean"],
                ),
                AssetPrompt(
                    asset_type="environment",
                    description="Neon-lit space station corridor with holographic displays",
                    style_tags=["sci-fi", "cyber", "glowing"],
                ),
                AssetPrompt(
                    asset_type="ui_icon",
                    description="Holographic targeting reticle",
                    style_tags=["sci-fi", "hologram", "minimal"],
                ),
            ],
        },
        "horror": {
            "palette": ColorPalette(
                primary="#8B0000",
                secondary="#2F4F4F",
                accent="#A9A9A9",
                background="#1A1A1A",
                text="#C0C0C0",
                ui_highlight="#FF4500",
            ),
            "typography": Typography(
                font_family="Creepster, cursive",
                heading_size=36,
                body_size=16,
                caption_size=12,
                letter_spacing=0.2,
            ),
            "hud_layout": HudLayout(
                minimap_position="bottom-right",
                health_bar_position="top-left",
                inventory_position="bottom-left",
                quest_log_position="top-right",
                chat_position="bottom-center",
                element_spacing=16,
            ),
            "asset_prompts": [
                AssetPrompt(
                    asset_type="character",
                    description="Twisted creature with elongated limbs and glowing eyes",
                    style_tags=["horror", "dark", "disturbing"],
                ),
                AssetPrompt(
                    asset_type="environment",
                    description="Abandoned asylum with flickering lights and blood stains",
                    style_tags=["horror", "gritty", "shadowy"],
                ),
                AssetPrompt(
                    asset_type="ui_icon",
                    description="Cracked skull icon for health",
                    style_tags=["horror", "skull", "ominous"],
                ),
            ],
        },
        "cyberpunk": {
            "palette": ColorPalette(
                primary="#FF00FF",
                secondary="#00FFFF",
                accent="#FFD700",
                background="#0A0A0A",
                text="#FFFFFF",
                ui_highlight="#FF1493",
            ),
            "typography": Typography(
                font_family="Share Tech Mono, monospace",
                heading_size=30,
                body_size=14,
                caption_size=10,
                letter_spacing=0.8,
            ),
            "hud_layout": HudLayout(
                minimap_position="top-right",
                health_bar_position="bottom-left",
                inventory_position="bottom-right",
                quest_log_position="top-left",
                chat_position="bottom-center",
                element_spacing=10,
            ),
            "asset_prompts": [
                AssetPrompt(
                    asset_type="character",
                    description="Augmented mercenary with cybernetic implants and neon tattoos",
                    style_tags=["cyberpunk", "neon", "dystopian"],
                ),
                AssetPrompt(
                    asset_type="environment",
                    description="Rain-soaked city street with holographic advertisements",
                    style_tags=["cyberpunk", "neon", "rainy"],
                ),
                AssetPrompt(
                    asset_type="ui_icon",
                    description="Digital chip icon for inventory",
                    style_tags=["cyberpunk", "digital", "glitch"],
                ),
            ],
        },
        "steampunk": {
            "palette": ColorPalette(
                primary="#8B4513",
                secondary="#D2691E",
                accent="#FFD700",
                background="#2F1B0E",
                text="#F5DEB3",
                ui_highlight="#FF8C00",
            ),
            "typography": Typography(
                font_family="IM Fell English, serif",
                heading_size=34,
                body_size=16,
                caption_size=12,
                letter_spacing=0.3,
            ),
            "hud_layout": HudLayout(
                minimap_position="top-left",
                health_bar_position="bottom-right",
                inventory_position="bottom-left",
                quest_log_position="top-right",
                chat_position="bottom-center",
                element_spacing=14,
            ),
            "asset_prompts": [
                AssetPrompt(
                    asset_type="character",
                    description="Aviator with brass goggles and leather gear",
                    style_tags=["steampunk", "victorian", "mechanical"],
                ),
                AssetPrompt(
                    asset_type="environment",
                    description="Airship dock with gears, pipes, and steam",
                    style_tags=["steampunk", "industrial", "copper"],
                ),
                AssetPrompt(
                    asset_type="ui_icon",
                    description="Gear-shaped icon for settings",
                    style_tags=["steampunk", "gear", "brass"],
                ),
            ],
        },
        "post-apocalyptic": {
            "palette": ColorPalette(
                primary="#6B8E23",
                secondary="#8B4513",
                accent="#FFD700",
                background="#3E2723",
                text="#D7CCC8",
                ui_highlight="#FF5722",
            ),
            "typography": Typography(
                font_family="Special Elite, monospace",
                heading_size=32,
                body_size=16,
                caption_size=12,
                letter_spacing=0.4,
            ),
            "hud_layout": HudLayout(
                minimap_position="bottom-left",
                health_bar_position="top-left",
                inventory_position="bottom-right",
                quest_log_position="top-right",
                chat_position="bottom-center",
                element_spacing=12,
            ),
            "asset_prompts": [
                AssetPrompt(
                    asset_type="character",
                    description="Wasteland survivor with makeshift armor and gas mask",
                    style_tags=["post-apocalyptic", "rugged", "scavenged"],
                ),
                AssetPrompt(
                    asset_type="environment",
                    description="Ruined city overgrown with vegetation and rusted cars",
                    style_tags=["post-apocalyptic", "overgrown", "desolate"],
                ),
                AssetPrompt(
                    asset_type="ui_icon",
                    description="Canteen icon for water",
                    style_tags=["post-apocalyptic", "survival", "rusty"],
                ),
            ],
        },
    }

    def __init__(self) -> None:
        """Initialize the subagent with supported genres."""
        self._supported_genres = set(self._GENRE_DESIGNS.keys())

    @property
    def supported_genres(self) -> List[str]:
        """Return the list of supported genres."""
        return sorted(self._supported_genres)

    def generate(self, genre: str) -> DesignSpec:
        """
        Generate a design specification for the given genre.

        Args:
            genre: The game genre (case-insensitive).

        Returns:
            DesignSpec: The design specification.

        Raises:
            ValueError: If the genre is not supported.
        """
        if not isinstance(genre, str):
            raise ValueError("Genre must be a string.")
        normalized = genre.strip().lower()
        if normalized not in self._supported_genres:
            raise ValueError(
                f"Unsupported genre '{genre}'. Supported genres: {', '.join(self.supported_genres)}"
            )
        data = self._GENRE_DESIGNS[normalized]
        return DesignSpec(
            genre=normalized,
            palette=data["palette"],
            typography=data["typography"],
            hud_layout=data["hud_layout"],
            asset_prompts=data["asset_prompts"],
        )