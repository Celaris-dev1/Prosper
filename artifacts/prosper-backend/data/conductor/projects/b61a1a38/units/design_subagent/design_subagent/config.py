from typing import Dict, Any
from pydantic import BaseModel
from .models import Genre, ColorPalette, Typography, HUDLayout, AssetPrompt

class DesignConfig(BaseModel):
    """
    Configuration for design elements, including defaults and genre-specific overrides.
    """
    default_palette: ColorPalette
    default_typography: Typography
    default_hud_layout: HUDLayout
    default_asset_prompts: AssetPrompt
    genre_overrides: Dict[Genre, Dict[str, Dict[str, Any]]] = {}

    @classmethod
    def load_default_config(cls) -> "DesignConfig":
        """
        Loads the default design configuration with predefined genre overrides.
        """
        # Define default values
        default_palette = ColorPalette(
            primary="#4CAF50", secondary="#8BC34A", accent="#FFC107",
            background="#212121", text_primary="#FFFFFF", text_secondary="#BDBDBD",
            wall="#757575"
        )
        default_typography = Typography(
            font_title="Press Start 2P", font_body="Roboto", font_ui="Press Start 2P",
            font_size_base=16
        )
        default_hud_layout = HUDLayout(
            score_position={'x': 20, 'y': 20, 'anchor': 'top-left'},
            lives_position={'x': 780, 'y': 20, 'anchor': 'top-right'},
            game_over_position={'x': 400, 'y': 300, 'anchor': 'center'},
            font_size_score=24,
            font_size_message=48
        )
        default_asset_prompts = AssetPrompt(
            snake_body="A simple, blocky green snake segment, pixel art style.",
            food_item="A red pixelated apple, classic arcade style.",
            wall="Dark grey pixelated wall block, simple and clear.",
            background_elements="Subtle dark grid pattern, pixel art.",
            power_up="A glowing yellow star, pixel art."
        )

        # Define genre-specific overrides
        genre_overrides = {
            Genre.ARCADE: {
                "palette": {
                    "primary": "#00FF00", "secondary": "#FFFF00", "accent": "#FF00FF",
                    "background": "#000000", "text_primary": "#FFFFFF", "text_secondary": "#00FF00",
                    "wall": "#808080"
                },
                "typography": {
                    "font_title": "Press Start 2P", "font_body": "Press Start 2P", "font_ui": "Press Start 2P",
                    "font_size_base": 18
                },
                "asset_prompts": {
                    "snake_body": "Bright green pixelated snake segment, classic arcade style.",
                    "food_item": "Shiny red pixelated cherry, arcade game style.",
                    "wall": "Dark grey pixelated wall with subtle scanlines, arcade.",
                    "background_elements": "Retro arcade game grid background, subtle neon glow.",
                    "power_up": "Flashing pixelated coin, arcade style."
                }
            },
            Genre.RETRO: {
                "palette": {
                    "primary": "#008080", "secondary": "#C0C0C0", "accent": "#FFD700",
                    "background": "#000080", "text_primary": "#FFFFFF", "text_secondary": "#C0C0C0",
                    "wall": "#404040"
                },
                "typography": {
                    "font_title": "VT323", "font_body": "VT323", "font_ui": "VT323",
                    "font_size_base": 16
                },
                "asset_prompts": {
                    "snake_body": "8-bit style green snake segment, very blocky.",
                    "food_item": "Simple 8-bit red square, retro game style.",
                    "wall": "Dark blue 8-bit wall blocks, very basic.",
                    "background_elements": "Simple dark blue background with faint 8-bit grid.",
                    "power_up": "Small 8-bit diamond, retro game style."
                }
            },
            Genre.SCI_FI: {
                "palette": {
                    "primary": "#00FFFF", "secondary": "#FF00FF", "accent": "#FFFF00",
                    "background": "#0A0A2A", "text_primary": "#00FFFF", "text_secondary": "#AAAAAA",
                    "wall": "#333366"
                },
                "typography": {
                    "font_title": "Orbitron", "font_body": "Share Tech Mono", "font_ui": "Orbitron",
                    "font_size_base": 17
                },
                "asset_prompts": {
                    "snake_body": "Sleek, glowing blue cybernetic snake segment, futuristic.",
                    "food_item": "Floating, pulsating energy orb, sci-fi style.",
                    "wall": "Metallic, glowing blue force field wall, futuristic.",
                    "background_elements": "Dark space background with distant stars and neon grid lines.",
                    "power_up": "Small, rotating holographic cube, sci-fi."
                }
            },
            Genre.FANTASY: {
                "palette": {
                    "primary": "#388E3C", "secondary": "#FFEB3B", "accent": "#D32F2F",
                    "background": "#42210B", "text_primary": "#F5F5DC", "text_secondary": "#D2B48C",
                    "wall": "#8B4513"
                },
                "typography": {
                    "font_title": "MedievalSharp", "font_body": "Merriweather", "font_ui": "MedievalSharp",
                    "font_size_base": 15
                },
                "asset_prompts": {
                    "snake_body": "Scaly, earthy green serpent segment, fantasy style.",
                    "food_item": "Glowing magical berry, fantasy forest style.",
                    "wall": "Rough stone wall blocks, ancient fantasy ruins.",
                    "background_elements": "Dark enchanted forest with glowing mushrooms and ancient trees.",
                    "power_up": "Mystical glowing rune, fantasy."
                }
            }
        }

        return cls(
            default_palette=default_palette,
            default_typography=default_typography,
            default_hud_layout=default_hud_layout,
            default_asset_prompts=default_asset_prompts,
            genre_overrides=genre_overrides
        )