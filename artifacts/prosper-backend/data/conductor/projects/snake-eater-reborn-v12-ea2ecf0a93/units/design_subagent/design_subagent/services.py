from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(game_genre):
    if game_genre == "survival":
        return ColorPalette("#FFC107", "#8BC34A", "#212121")
    else:
        return ColorPalette("#2196F3", "#9C27B0", "#FFFFFF")

def validate_hud_layout(layout: HUDLayout):
    if layout.layout_type not in ["horizontal", "vertical"]:
        raise ValueError("Invalid layout type")
    if layout.font_size < 10:
        raise ValueError("Font size too small")
    return True

def check_typography_consistency(typography: Typography, min_line_height=1.2):
    if typography.line_height < min_line_height * typography.font_size:
        raise ValueError("Line height inconsistent with font size")
    return True