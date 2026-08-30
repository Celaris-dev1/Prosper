from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(theme="desert"):
    if theme == "desert":
        return ColorPalette("#F7D2C4", "#8B9467", "#F5F5DC")
    else:
        raise ValueError("Unsupported theme")

def validate_hud_layout(layout: HUDLayout):
    if layout.layout_type not in ["horizontal", "vertical"]:
        raise ValueError("Invalid layout type")
    if layout.font_size < 10:
        raise ValueError("Font size too small")
    return True

def check_typography_consistency(typography: Typography, min_font_size=12, min_line_height=1.2):
    if typography.font_size < min_font_size:
        raise ValueError("Font size too small")
    if typography.line_height < min_line_height:
        raise ValueError("Line height too small")
    return True