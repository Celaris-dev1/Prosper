from design_subagent.models import Typography
from typing import Dict

def generate_typography(genre: str, theme: str) -> Typography:
    """
    Generates genre-aware typography choices for the game.

    Args:
        genre (str): The game genre (e.g., "platformer", "RPG").
        theme (str): The game's visual theme (e.g., "retro", "cyberpunk").

    Returns:
        Typography: A generated typography set.
    """
    genre = genre.lower()
    theme = theme.lower()

    # Default typography
    typography = Typography(
        header_font="Roboto Black",
        body_font="Roboto",
        ui_font="Roboto Medium",
        font_sizes={
            "h1": 48, "h2": 36, "h3": 24, "body": 18, "ui_large": 20, "ui_small": 14
        },
        notes="Default modern typography"
    )

    if "platformer" in genre:
        if "retro" in theme or "pixel" in theme:
            typography = Typography(
                header_font="Press Start 2P",
                body_font="Pixeloid Sans",
                ui_font="Pixeloid Mono",
                font_sizes={
                    "h1": 32, "h2": 24, "h3": 18, "body": 14, "ui_large": 16, "ui_small": 12
                },
                notes="Retro Pixel Platformer Typography"
            )
        elif "cyberpunk" in theme:
            typography = Typography(
                header_font="Orbitron Black",
                body_font="Rajdhani",
                ui_font="Share Tech Mono",
                font_sizes={
                    "h1": 52, "h2": 40, "h3": 28, "body": 20, "ui_large": 22, "ui_small": 16
                },
                notes="Cyberpunk Platformer Typography"
            )
        elif "fantasy" in theme:
            typography = Typography(
                header_font="MedievalSharp",
                body_font="Merriweather",
                ui_font="Cinzel Decorative",
                font_sizes={
                    "h1": 50, "h2": 38, "h3": 26, "body": 19, "ui_large": 21, "ui_small": 15
                },
                notes="Fantasy Platformer Typography"
            )
        else: # Modern/Generic Platformer
            typography = Typography(
                header_font="Bebas Neue",
                body_font="Open Sans",
                ui_font="Montserrat",
                font_sizes={
                    "h1": 48, "h2": 36, "h3": 24, "body": 18, "ui_large": 20, "ui_small": 14
                },
                notes="Modern Platformer Typography"
            )
    # Add more genre/theme specific logic here

    return typography