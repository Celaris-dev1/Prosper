"""Design generation services."""

from typing import Dict, List

from .models import (
    AssetPrompt,
    ColorPalette,
    DesignSpec,
    Genre,
    HudLayout,
    Typography,
)

# Static design templates per genre.
# In a real implementation these could be loaded from a database or config file.
_DESIGN_TEMPLATES: Dict[Genre, DesignSpec] = {
    Genre.ARCADE: DesignSpec(
        genre=Genre.ARCADE,
        palette=ColorPalette(
            primary="#FF6B35",
            secondary="#FFD166",
            accent="#06D6A0",
            background="#073B4C",
            text="#FFFFFF",
        ),
        typography=Typography(
            font_family="'Press Start 2P', monospace",
            heading_size=32,
            body_size=16,
            letter_spacing=2.0,
        ),
        hud_layout=HudLayout(
            score_position=(0.05, 0.05),
            lives_position=(0.05, 0.15),
            powerup_position=(0.95, 0.05),
            message_position=(0.5, 0.5),
        ),
        asset_prompts=[
            AssetPrompt(
                asset_type="background",
                prompt="Vibrant arcade background with neon grid and retro patterns",
            ),
            AssetPrompt(
                asset_type="snake_head",
                prompt="Pixel art snake head with glowing eyes, arcade style",
            ),
            AssetPrompt(
                asset_type="food",
                prompt="Pixel art apple with glossy highlight, arcade style",
            ),
        ],
    ),
    Genre.RETRO: DesignSpec(
        genre=Genre.RETRO,
        palette=ColorPalette(
            primary="#2A9D8F",
            secondary="#E9C46A",
            accent="#F4A261",
            background="#264653",
            text="#F1FAEE",
        ),
        typography=Typography(
            font_family="'Courier New', monospace",
            heading_size=28,
            body_size=14,
            letter_spacing=1.0,
        ),
        hud_layout=HudLayout(
            score_position=(0.1, 0.1),
            lives_position=(0.1, 0.2),
            powerup_position=(0.9, 0.1),
            message_position=(0.5, 0.5),
        ),
        asset_prompts=[
            AssetPrompt(
                asset_type="background",
                prompt="Retro 8-bit background with pixelated clouds and mountains",
            ),
            AssetPrompt(
                asset_type="snake_head",
                prompt="8-bit pixel snake head with simple blocky design",
            ),
            AssetPrompt(
                asset_type="food",
                prompt="8-bit pixel cherry with leaf, retro style",
            ),
        ],
    ),
    Genre.NEON: DesignSpec(
        genre=Genre.NEON,
        palette=ColorPalette(
            primary="#FF007F",
            secondary="#00E5FF",
            accent="#FFEA00",
            background="#0D0221",
            text="#FFFFFF",
        ),
        typography=Typography(
            font_family="'Orbitron', sans-serif",
            heading_size=36,
            body_size=18,
            letter_spacing=3.0,
        ),
        hud_layout=HudLayout(
            score_position=(0.05, 0.05),
            lives_position=(0.05, 0.15),
            powerup_position=(0.95, 0.05),
            message_position=(0.5, 0.5),
        ),
        asset_prompts=[
            AssetPrompt(
                asset_type="background",
                prompt="Neon-lit cityscape with glowing signs and reflections",
            ),
            AssetPrompt(
                asset_type="snake_head",
                prompt="Neon snake head with glowing outline and cyberpunk details",
            ),
            AssetPrompt(
                asset_type="food",
                prompt="Neon glowing orb as food, futuristic style",
            ),
        ],
    ),
    Genre.CYBERPUNK: DesignSpec(
        genre=Genre.CYBERPUNK,
        palette=ColorPalette(
            primary="#00FF9F",
            secondary="#FF003C",
            accent="#FFD700",
            background="#0A0A0A",
            text="#E0E0E0",
        ),
        typography=Typography(
            font_family="'Share Tech Mono', monospace",
            heading_size=30,
            body_size=15,
            letter_spacing=2.5,
        ),
        hud_layout=HudLayout(
            score_position=(0.05, 0.05),
            lives_position=(0.05, 0.15),
            powerup_position=(0.95, 0.05),
            message_position=(0.5, 0.5),
        ),
        asset_prompts=[
            AssetPrompt(
                asset_type="background",
                prompt="Cyberpunk city with rain, neon signs, and dark alleys",
            ),
            AssetPrompt(
                asset_type="snake_head",
                prompt="Cyberpunk snake head with metallic plating and glowing circuits",
            ),
            AssetPrompt(
                asset_type="food",
                prompt="Cyberpunk data chip as food, glowing edges",
            ),
        ],
    ),
    Genre.CLASSIC: DesignSpec(
        genre=Genre.CLASSIC,
        palette=ColorPalette(
            primary="#4CAF50",
            secondary="#8BC34A",
            accent="#FFC107",
            background="#1B5E20",
            text="#FFFFFF",
        ),
        typography=Typography(
            font_family="'Arial', sans-serif",
            heading_size=24,
            body_size=12,
            letter_spacing=0.5,
        ),
        hud_layout=HudLayout(
            score_position=(0.1, 0.1),
            lives_position=(0.1, 0.2),
            powerup_position=(0.9, 0.1),
            message_position=(0.5, 0.5),
        ),
        asset_prompts=[
            AssetPrompt(
                asset_type="background",
                prompt="Simple green field with subtle grid, classic snake game",
            ),
            AssetPrompt(
                asset_type="snake_head",
                prompt="Simple green snake head with black eyes, classic style",
            ),
            AssetPrompt(
                asset_type="food",
                prompt="Simple red square as food, classic style",
            ),
        ],
    ),
}


def list_genres() -> List[str]:
    """Return all supported genre names."""
    return [genre.value for genre in Genre]


def generate_design_spec(genre: Genre) -> DesignSpec:
    """Generate a design specification for the given genre.

    Args:
        genre: The genre for which to generate a design.

    Returns:
        A DesignSpec instance.

    Raises:
        ValueError: If the genre is not supported.
    """
    if genre not in _DESIGN_TEMPLATES:
        raise ValueError(f"Unsupported genre: {genre}")
    return _DESIGN_TEMPLATES[genre]