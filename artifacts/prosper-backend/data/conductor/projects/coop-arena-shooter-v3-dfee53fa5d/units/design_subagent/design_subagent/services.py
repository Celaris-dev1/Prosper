from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(theme="default"):
    # Simplified example; actual implementation could involve more complex logic or external data
    if theme == "default":
        return ColorPalette("#123456", "#789012", "#FFFFFF")
    else:
        raise ValueError("Unsupported theme")

def validate_hud_layout(layout: HUDLayout):
    if layout.layout_type not in ["horizontal", "vertical"]:
        raise ValueError("Invalid layout type")
    if layout.font_size < 10 or layout.font_size > 24:
        raise ValueError("Font size out of range")
    if layout.margin < 5 or layout.margin > 20:
        raise ValueError("Margin out of range")

def ensure_typography_consistency(typography: Typography):
    if typography.font_size < 12 or typography.font_size > 18:
        raise ValueError("Font size out of recommended range for typography")
    if typography.line_height / typography.font_size < 1.2:
        raise ValueError("Line height too small relative to font size")