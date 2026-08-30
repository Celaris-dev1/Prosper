from .models import ColorPalette, HUDLayout, Typography

def generate_color_palette(theme: str) -> ColorPalette:
    # Example implementation, adjust based on actual theme logic
    themes = {
        "light": ("#FFFFFF", "#CCCCCC", "#000000"),
        "dark": ("#000000", "#333333", "#FFFFFF")
    }
    return ColorPalette(*themes.get(theme, ("#FFFFFF", "#CCCCCC", "#000000")))

def validate_hud_layout(layout: HUDLayout) -> bool:
    # Basic validation, ensure positions are within bounds and font size is reasonable
    return (0 <= layout.score_position[0] <= 100 and 0 <= layout.score_position[1] <= 100 and
            0 <= layout.health_position[0] <= 100 and 0 <= layout.health_position[1] <= 100 and
            10 <= layout.font_size <= 48)

def check_typography_consistency(typography: Typography, layout: HUDLayout) -> bool:
    # Check if typography font size matches HUD layout font size
    return typography.font_size == layout.font_size