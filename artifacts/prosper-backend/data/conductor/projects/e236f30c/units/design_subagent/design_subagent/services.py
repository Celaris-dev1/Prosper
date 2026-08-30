from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(theme="sci-fi"):
    if theme == "sci-fi":
        return ColorPalette.sci_fi_default()
    else:
        raise NotImplementedError("Only sci-fi theme is currently supported")

def validate_hud_layout(layout: HUDLayout):
    # Basic validation example; expand as needed
    if layout.layout_type not in ["fullscreen", "windowed"] or layout.font_size < 12 or layout.margin < 5:
        raise ValueError("Invalid HUD Layout Parameters")
    return True

def ensure_typography_consistency(typography: Typography):
    # Basic consistency check; expand as needed
    if typography.font_family not in ["Arial", "Verdana"] or not isinstance(typography.font_sizes, dict):
        raise ValueError("Invalid Typography Configuration")
    return True