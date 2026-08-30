"""Design service: generates genre-aware design specifications."""

from copy import deepcopy
from typing import Dict, List

from .models import (
    ColorPalette,
    HUDLayout,
    Typography,
    AssetPrompt,
    DesignSpec,
)

ALLOWED_GENRES = {"sci-fi", "cyberpunk", "fantasy", "steampunk"}

# Default design specs per genre.
_DESIGN_SPECS: Dict[str, DesignSpec] = {
    "sci-fi": DesignSpec(
        genre="sci-fi",
        palette=ColorPalette(
            primary="#00BFFF",
            secondary="#1E90FF",
            accent="#FFD700",
            background="#0A0E1A",
            text="#E0E6F0",
            danger="#FF4444",
            success="#44FF44",
            warning="#FFAA00",
        ),
        hud=HUDLayout(
            minimap_position="bottom-left",
            health_bar_position="bottom-center",
            shield_bar_position="bottom-center",
            weapon_status_position="bottom-right",
            target_info_position="top-right",
            message_log_position="top-left",
            scale=1.0,
            opacity=0.85,
        ),
        typography=Typography(
            font_family="Orbitron, sans-serif",
            base_size=16,
            heading_size=28,
            subheading_size=22,
            body_size=14,
            small_size=12,
            weights={"regular": 400, "bold": 700, "light": 300},
        ),
        asset_prompt=AssetPrompt(
            ship_prompt="Sleek, angular spaceship with glowing blue accents, high-tech panels, sci-fi style",
            environment_prompt="Deep space nebula with stars, distant planets, futuristic space station",
            ui_prompt="Holographic interface with blue and gold highlights, clean lines, sci-fi HUD",
        ),
        description="Classic space opera sci-fi with bright blues and gold accents.",
        tags=["space", "futuristic", "clean"],
    ),
    "cyberpunk": DesignSpec(
        genre="cyberpunk",
        palette=ColorPalette(
            primary="#FF00FF",
            secondary="#00FFFF",
            accent="#FFD700",
            background="#0D0D0D",
            text="#C0C0C0",
            danger="#FF0040",
            success="#00FF80",
            warning="#FFAA00",
        ),
        hud=HUDLayout(
            minimap_position="bottom-left",
            health_bar_position="bottom-center",
            shield_bar_position="bottom-center",
            weapon_status_position="bottom-right",
            target_info_position="top-right",
            message_log_position="top-left",
            scale=1.1,
            opacity=0.9,
        ),
        typography=Typography(
            font_family="Share Tech Mono, monospace",
            base_size=16,
            heading_size=26,
            subheading_size=20,
            body_size=14,
            small_size=11,
            weights={"regular": 400, "bold": 700, "light": 300},
        ),
        asset_prompt=AssetPrompt(
            ship_prompt="Neon-lit cyberpunk ship with magenta and cyan accents, dark metallic hull, digital glitches",
            environment_prompt="Rain-soaked neon city, holographic advertisements, dark alleys with glowing signs",
            ui_prompt="Glitchy HUD with neon colors, pixelated edges, cyberpunk interface",
        ),
        description="Dark, neon-drenched cyberpunk with magenta and cyan.",
        tags=["neon", "dark", "glitch"],
    ),
    "fantasy": DesignSpec(
        genre="fantasy",
        palette=ColorPalette(
            primary="#8B4513",
            secondary="#DAA520",
            accent="#00FF7F",
            background="#1A1A2E",
            text="#F5F5DC",
            danger="#FF4500",
            success="#32CD32",
            warning="#FFD700",
        ),
        hud=HUDLayout(
            minimap_position="bottom-left",
            health_bar_position="bottom-center",
            shield_bar_position="bottom-center",
            weapon_status_position="bottom-right",
            target_info_position="top-right",
            message_log_position="top-left",
            scale=0.95,
            opacity=0.8,
        ),
        typography=Typography(
            font_family="Cinzel, serif",
            base_size=16,
            heading_size=30,
            subheading_size=24,
            body_size=14,
            small_size=12,
            weights={"regular": 400, "bold": 700, "light": 300},
        ),
        asset_prompt=AssetPrompt(
            ship_prompt="Ornate wooden ship with glowing runes, fantasy sails, magical aura",
            environment_prompt="Mystical forest with floating islands, ancient ruins, magical waterfalls",
            ui_prompt="Ornate HUD with gold filigree, parchment textures, fantasy interface",
        ),
        description="High fantasy with earthy tones and magical green accents.",
        tags=["magic", "medieval", "ornate"],
    ),
    "steampunk": DesignSpec(
        genre="steampunk",
        palette=ColorPalette(
            primary="#B87333",
            secondary="#8B4513",
            accent="#FFD700",
            background="#2F1B0E",
            text="#F5DEB3",
            danger="#FF4500",
            success="#32CD32",
            warning="#FFAA00",
        ),
        hud=HUDLayout(
            minimap_position="bottom-left",
            health_bar_position="bottom-center",
            shield_bar_position="bottom-center",
            weapon_status_position="bottom-right",
            target_info_position="top-right",
            message_log_position="top-left",
            scale=1.0,
            opacity=0.85,
        ),
        typography=Typography(
            font_family="Special Elite, cursive",
            base_size=16,
            heading_size=28,
            subheading_size=22,
            body_size=14,
            small_size=12,
            weights={"regular": 400, "bold": 700, "light": 300},
        ),
        asset_prompt=AssetPrompt(
            ship_prompt="Brass and copper airship with gears, steam pipes, Victorian design",
            environment_prompt="Industrial city with steam engines, airships, clockwork machinery",
            ui_prompt="Brass and leather HUD with gears, gauges, steampunk interface",
        ),
        description="Steampunk with brass, copper, and warm browns.",
        tags=["victorian", "industrial", "brass"],
    ),
}


def get_design_spec(genre: str) -> DesignSpec:
    """Return a deep copy of the design spec for the given genre.

    Args:
        genre: One of ALLOWED_GENRES.

    Returns:
        DesignSpec for the genre.

    Raises:
        ValueError: If genre is not allowed.
    """
    if not isinstance(genre, str) or genre.strip() == "":
        raise ValueError("Genre must be a non-empty string.")
    genre_lower = genre.strip().lower()
    if genre_lower not in ALLOWED_GENRES:
        raise ValueError(
            f"Unknown genre '{genre}'. Allowed genres: {sorted(ALLOWED_GENRES)}"
        )
    return deepcopy(_DESIGN_SPECS[genre_lower])


def get_all_design_specs() -> Dict[str, DesignSpec]:
    """Return a deep copy of all design specs keyed by genre."""
    return {genre: deepcopy(spec) for genre, spec in _DESIGN_SPECS.items()}


def generate_asset_prompt(ship_class: str, genre: str) -> str:
    """Generate a detailed asset prompt for a ship class in a given genre.

    Args:
        ship_class: One of the six ship classes (e.g., "Frigate").
        genre: One of ALLOWED_GENRES.

    Returns:
        A string prompt suitable for image generation.

    Raises:
        ValueError: If ship_class or genre is invalid.
    """
    valid_ship_classes = {
        "Frigate",
        "Destroyer",
        "Cruiser",
        "Battleship",
        "Carrier",
        "Mother Ship",
    }
    if not isinstance(ship_class, str) or ship_class.strip() == "":
        raise ValueError("ship_class must be a non-empty string.")
    ship_class_clean = ship_class.strip()
    if ship_class_clean not in valid_ship_classes:
        raise ValueError(
            f"Unknown ship class '{ship_class}'. Valid classes: {sorted(valid_ship_classes)}"
        )

    spec = get_design_spec(genre)
    base_prompt = spec.asset_prompt.ship_prompt
    return f"{base_prompt}, {ship_class_clean} class, {spec.description}"