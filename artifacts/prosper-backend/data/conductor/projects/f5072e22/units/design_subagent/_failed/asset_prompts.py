"""Asset prompt generation for game assets."""

from typing import Dict, List, Optional

from palette import get_palette
from typography import default_typography


def generate_character_prompt(genre: str, role: str, description: str) -> str:
    """Generate a text prompt for a character asset.

    Args:
        genre: Game genre.
        role: Character role (e.g., 'warrior', 'mage').
        description: Additional description.

    Returns:
        A prompt string suitable for an image generation model.
    """
    palette = get_palette(genre)
    prompt = (
        f"A {role} character in a {genre} game, "
        f"with primary color {palette['primary']}, "
        f"accent color {palette['accent']}, "
        f"background {palette['background']}. "
        f"Description: {description}."
    )
    return prompt


def generate_environment_prompt(genre: str, location: str, time_of_day: str) -> str:
    """Generate a prompt for an environment asset.

    Args:
        genre: Game genre.
        location: Location name (e.g., 'forest', 'city').
        time_of_day: 'day', 'night', 'dusk', etc.

    Returns:
        A prompt string.
    """
    palette = get_palette(genre)
    prompt = (
        f"A {time_of_day} scene in a {location} within a {genre} game, "
        f"using color palette: primary {palette['primary']}, "
        f"secondary {palette['secondary']}, "
        f"accent {palette['accent']}. "
        f"Background color: {palette['background']}."
    )
    return prompt


def generate_ui_prompt(genre: str, component: str) -> str:
    """Generate a prompt for a UI element.

    Args:
        genre: Game genre.
        component: UI component name (e.g., 'health bar', 'button').

    Returns:
        A prompt string.
    """
    palette = get_palette(genre)
    typography = default_typography()
    title_style = typography.get_style("title")
    prompt = (
        f"A {component} for a {genre} game, "
        f"using colors: primary {palette['primary']}, "
        f"accent {palette['accent']}, "
        f"text color {palette['text']}. "
        f"Font: {title_style.family}, size {title_style.size}."
    )
    return prompt
