from design_subagent.models import ColorPalette

def generate_palette(genre: str, theme: str) -> ColorPalette:
    """
    Generates a genre-aware color palette for the game.

    Args:
        genre (str): The game genre (e.g., "platformer", "RPG", "shooter").
        theme (str): The game's visual theme (e.g., "retro", "cyberpunk", "fantasy").

    Returns:
        ColorPalette: A generated color palette.
    """
    genre = genre.lower()
    theme = theme.lower()

    # Default palette
    palette = ColorPalette(
        primary="#FFD700",  # Gold
        secondary="#FFA500",  # Orange
        accent="#FF4500",  # Orange-Red
        background="#1A1A2E",  # Dark Blue
        text="#E0E0E0",  # Light Grey
        ui_elements="#4CAF50",  # Green
        hazard="#FF0000",  # Red
        coin="#FFD700",  # Gold
        notes="Default palette"
    )

    if "platformer" in genre:
        if "retro" in theme or "pixel" in theme:
            palette = ColorPalette(
                primary="#00A0E4",  # Sky Blue
                secondary="#FFD700",  # Gold (for coins)
                accent="#FF0000",  # Red (for hazards)
                background="#2C3E50",  # Dark Grey-Blue
                text="#ECF0F1",  # Light Grey
                ui_elements="#27AE60",  # Emerald Green
                hazard="#E74C3C",  # Alizarin Red
                coin="#F1C40F",  # Sunflower Yellow
                notes="Retro Platformer Palette"
            )
        elif "cyberpunk" in theme:
            palette = ColorPalette(
                primary="#00FFFF",  # Cyan
                secondary="#FF00FF",  # Magenta
                accent="#FFFF00",  # Yellow
                background="#0A0A0A",  # Near Black
                text="#00FF00",  # Neon Green
                ui_elements="#8A2BE2",  # Blue Violet
                hazard="#FF4500",  # Orange Red
                coin="#FFD700",  # Gold
                notes="Cyberpunk Platformer Palette"
            )
        elif "fantasy" in theme:
            palette = ColorPalette(
                primary="#8B4513",  # Saddle Brown
                secondary="#D2B48C",  # Tan
                accent="#556B2F",  # Dark Olive Green
                background="#4682B4",  # Steel Blue
                text="#F5DEB3",  # Wheat
                ui_elements="#3CB371",  # Medium Sea Green
                hazard="#B22222",  # Firebrick
                coin="#FFD700",  # Gold
                notes="Fantasy Platformer Palette"
            )
        else: # Modern/Generic Platformer
            palette = ColorPalette(
                primary="#3498DB",  # Peter River Blue
                secondary="#F39C12",  # Orange
                accent="#E74C3C",  # Alizarin Red
                background="#2C3E50",  # Dark Grey-Blue
                text="#ECF0F1",  # Light Grey
                ui_elements="#2ECC71",  # Emerald Green
                hazard="#C0392B",  # Pomegranate
                coin="#F1C40F",  # Sunflower Yellow
                notes="Modern Platformer Palette"
            )
    # Add more genre/theme specific logic here
    # For now, we'll keep it focused on platformer as per project description.

    return palette