from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(theme="space"):
    if theme == "space":
        return ColorPalette("#03055B", "#FFFFFF", "#000000")
    else:
        raise ValueError("Unsupported theme")

def validate_hud_layout(layout: HUDLayout):
    if layout.layout_type not in ["horizontal", "vertical"]:
        raise ValueError("Invalid layout type")
    if layout.font_size < 10:
        raise ValueError("Font size too small")
    return True

def ensure_typography_consistency(typography: Typography):
    if not isinstance(typography.font_sizes, dict):
        raise ValueError("Font sizes must be a dictionary")
    return True