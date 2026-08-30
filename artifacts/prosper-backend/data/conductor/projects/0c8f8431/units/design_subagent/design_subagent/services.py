from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(theme="space"):
    if theme == "space":
        return ColorPalette.default_space_blaster()
    else:
        raise ValueError("Unsupported theme")

def validate_hud_layout(layout: HUDLayout):
    if not isinstance(layout.score_font, str) or not isinstance(layout.health_font, str):
        raise ValueError("Font names must be strings")
    if not isinstance(layout.font_size, int) or layout.font_size < 12:
        raise ValueError("Font size must be an integer greater than 12")
    return True

def ensure_typography_consistency(typography: Typography, layout: HUDLayout):
    if typography.font_size != layout.font_size:
        raise Warning("Typography font size does not match HUD layout font size")
    return typography