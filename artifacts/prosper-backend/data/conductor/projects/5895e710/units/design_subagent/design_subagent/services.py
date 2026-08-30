from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(gamemode: str) -> ColorPalette:
    # Simplified example, actual implementation may vary based on gamemode
    if gamemode == "dark":
        return ColorPalette("#333", "#666", "#000")
    else:
        return ColorPalette("#FFF", "#CCC", "#FFF")

def validate_hud_layout(layout: HUDLayout) -> bool:
    # Basic validation, adjust according to actual requirements
    return layout.font_size > 0 and layout.margin >= 0

def get_typography_style(theme: str) -> Typography:
    # Simplified theme handling
    if theme == "modern":
        return Typography("Arial", 14, "#000" if theme == "modern" else "#FFF")
    else:
        return Typography("Verdana", 12, "#000" if theme == "modern" else "#FFF")