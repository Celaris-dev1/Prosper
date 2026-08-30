from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(theme="default"):
    # Example generation based on theme
    if theme == "default":
        return ColorPalette("#3498db", "#2ecc71", "#f1f1f1")
    else:
        raise NotImplementedError("Only 'default' theme is currently supported")

def validate_hud_layout(layout: HUDLayout):
    # Basic validation example
    if layout.layout_type not in ["compact", "expanded"]:
        raise ValueError("Invalid layout type")
    if not (12 <= layout.font_size <= 24):
        raise ValueError("Font size out of recommended range")

def ensure_typography_consistency(typography: Typography, expected_family="Open Sans"):
    if typography.font_family != expected_family:
        raise Warning(f"Typography family mismatch. Expected {expected_family}, got {typography.font_family}")