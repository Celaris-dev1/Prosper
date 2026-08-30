from .models import Typography, ColorPalette, HUDLayout

def generate_asset_prompts(game_theme: str) -> dict:
    prompts = {
        "color_palette": ColorPalette.default_crb().__dict__,
        "hud_layout": HUDLayout.standard_crb().__dict__,
        "typography": Typography.game_typography().__dict__
    }
    # TO DO: Implement theme-specific adjustments
    return prompts