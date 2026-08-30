from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(theme: str) -> ColorPalette:
    # Example implementation, actual logic may vary based on theme
    if theme == "dark":
        return ColorPalette("#333", "#666", "#000")
    else:
        return ColorPalette("#FFF", "#CCC", "#FFFFFF")

def validate_hud_layout(layout: HUDLayout) -> bool:
    # Basic validation, adjust according to actual requirements
    return layout.font_size > 10 and layout.margin > 5

def check_typography_consistency(typography: Typography, min_font_size: int = 12) -> bool:
    return typography.font_size >= min_font_size