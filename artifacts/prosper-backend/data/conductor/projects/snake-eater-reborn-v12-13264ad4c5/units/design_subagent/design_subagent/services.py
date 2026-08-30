"""Service for generating design specifications based on genre."""

from typing import Dict

from .models import AssetPrompt, ColorPalette, DesignSpec, HudLayout, Typography

# Predefined design specs for known genres.
# In a real system this could be loaded from a database or config.
_DESIGN_SPECS: Dict[str, DesignSpec] = {
    "desert": DesignSpec(
        genre="desert",
        palette=ColorPalette(
            primary="#D2A679",
            secondary="#8B5A2B",
            accent="#FF6B35",
            background="#F5DEB3",
            text="#3E2723",
            ui="#A0522D",
        ),
        typography=Typography(
            font_family="'Courier New', monospace",
            heading_font="'Impact', sans-serif",
            base_size=16,
            heading_size=32,
            line_height=1.5,
        ),
        hud_layout=HudLayout(
            score_position="top-left",
            health_position="top-right",
            minimap_position="bottom-right",
            padding=12,
        ),
        asset_prompts=[
            AssetPrompt(
                asset_type="snake",
                prompt="A stylized desert snake with sandy scales and a subtle diamond pattern",
                style="vector",
            ),
            AssetPrompt(
                asset_type="food",
                prompt="A glowing cactus fruit or desert berry, vibrant and appetizing",
                style="vector",
            ),
            AssetPrompt(
                asset_type="background",
                prompt="A vast desert landscape with dunes, cacti, and a warm sunset sky",
                style="painterly",
            ),
        ],
    ),
    "space": DesignSpec(
        genre="space",
        palette=ColorPalette(
            primary="#4A90E2",
            secondary="#9013FE",
            accent="#F5A623",
            background="#0B0C10",
            text="#FFFFFF",
            ui="#1F2833",
        ),
        typography=Typography(
            font_family="'Orbitron', sans-serif",
            heading_font="'Audiowide', cursive",
            base_size=18,
            heading_size=36,
            line_height=1.4,
        ),
        hud_layout=HudLayout(
            score_position="top-center",
            health_position="bottom-left",
            minimap_position="bottom-right",
            inventory_position="top-right",
            padding=15,
        ),
        asset_prompts=[
            AssetPrompt(
                asset_type="snake",
                prompt="A sleek metallic snake with neon circuit patterns, floating in zero gravity",
                style="sci-fi",
            ),
            AssetPrompt(
                asset_type="food",
                prompt="A glowing energy orb or asteroid fragment with a luminous core",
                style="sci-fi",
            ),
            AssetPrompt(
                asset_type="background",
                prompt="A deep space vista with stars, nebulae, and a distant planet",
                style="digital art",
            ),
        ],
    ),
    "underwater": DesignSpec(
        genre="underwater",
        palette=ColorPalette(
            primary="#00BFFF",
            secondary="#1E90FF",
            accent="#FFD700",
            background="#003366",
            text="#E0FFFF",
            ui="#4682B4",
        ),
        typography=Typography(
            font_family="'Trebuchet MS', sans-serif",
            heading_font="'Georgia', serif",
            base_size=15,
            heading_size=30,
            line_height=1.6,
        ),
        hud_layout=HudLayout(
            score_position="top-left",
            health_position="top-right",
            minimap_position="bottom-left",
            padding=10,
        ),
        asset_prompts=[
            AssetPrompt(
                asset_type="snake",
                prompt="A translucent sea snake with bioluminescent stripes and fins",
                style="underwater",
            ),
            AssetPrompt(
                asset_type="food",
                prompt="A glowing jellyfish or a cluster of luminous plankton",
                style="underwater",
            ),
            AssetPrompt(
                asset_type="background",
                prompt="A vibrant coral reef with sun rays filtering through the water",
                style="underwater",
            ),
        ],
    ),
}

# Default fallback for unknown genres.
_DEFAULT_SPEC = DesignSpec(
    genre="generic",
    palette=ColorPalette(
        primary="#333333",
        secondary="#666666",
        accent="#FF0000",
        background="#FFFFFF",
        text="#000000",
        ui="#CCCCCC",
    ),
    typography=Typography(
        font_family="'Arial', sans-serif",
        heading_font="'Helvetica', sans-serif",
        base_size=16,
        heading_size=32,
        line_height=1.5,
    ),
    hud_layout=HudLayout(
        score_position="top-left",
        health_position="top-right",
        padding=10,
    ),
    asset_prompts=[
        AssetPrompt(
            asset_type="snake",
            prompt="A simple snake with a neutral color scheme",
            style="flat",
        ),
        AssetPrompt(
            asset_type="food",
            prompt="A simple food pellet with a contrasting color",
            style="flat",
        ),
        AssetPrompt(
            asset_type="background",
            prompt="A plain background with subtle texture",
            style="flat",
        ),
    ],
)


class DesignService:
    """Service to generate design specifications."""

    def __init__(self) -> None:
        self._specs = _DESIGN_SPECS
        self._default = _DEFAULT_SPEC

    def generate(self, genre: str) -> DesignSpec:
        """Return a design spec for the given genre.

        Args:
            genre: The game genre (case-insensitive).

        Returns:
            A DesignSpec instance. Falls back to a generic spec if genre is unknown.
        """
        normalized = genre.strip().lower()
        return self._specs.get(normalized, self._default)


# Convenience function for direct use.
def generate_design_spec(genre: str) -> DesignSpec:
    """Generate a design spec for a genre (convenience wrapper)."""
    service = DesignService()
    return service.generate(genre)