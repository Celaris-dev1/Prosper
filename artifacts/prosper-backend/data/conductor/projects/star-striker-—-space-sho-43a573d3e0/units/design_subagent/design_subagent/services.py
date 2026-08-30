from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(theme="space"):
    if theme == "space":
        return ColorPalette("#03055B", "#FFFFFF", "#000000")
    else:
        raise NotImplementedError("Only 'space' theme is currently supported")

def validate_hud_layout(layout: HUDLayout):
    if layout.layout_type not in ["horizontal", "vertical"]:
        raise ValueError("Invalid layout type")
    if layout.font_size < 8 or layout.font_size > 24:
        raise ValueError("Font size out of recommended range")
    if layout.margin < 5 or layout.margin > 20:
        raise ValueError("Margin out of recommended range")
    return True

def ensure_typography_consistency(typography: Typography):
    if not isinstance(typography.font_sizes, dict) or "title" not in typography.font_sizes or "body" not in typography.font_sizes:
        raise ValueError("Typography font sizes must be a dict with 'title' and 'body' keys")
    return True