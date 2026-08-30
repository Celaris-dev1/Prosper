from .models import Typography, ColorPalette, HUDLayout

def generate_asset_prompt(theme: str) -> str:
    """Generates an asset creation prompt based on the theme."""
    if theme == "summer":
        return "Create vibrant, sunny assets."
    elif theme == "space":
        return "Design futuristic, galaxy-themed assets."
    else:
        return "Create generic, colorful game assets."

def validate_game_theme(palette: ColorPalette, layout: HUDLayout, typography: Typography) -> bool:
    """Validates if the game theme elements contrast well."""
    # Simplified validation for demonstration
    if palette.primary != palette.background and layout.margin > 5 and typography.font_size > 18:
        return True
    return False