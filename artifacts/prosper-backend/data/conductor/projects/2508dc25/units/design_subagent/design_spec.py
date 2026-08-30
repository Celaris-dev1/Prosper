"""Design subagent main module.

Aggregates palette, HUD layout, typography, and asset prompts for a genre.
Consumed by downstream systems (e.g., rendering, UI, asset generation).
"""

from dataclasses import dataclass
from typing import Dict, List

from palette import get_palette, validate_genre
from hud import get_hud_layout, HUDLayout
from typography import get_typography, TypographySpec


@dataclass(frozen=True)
class DesignSpec:
    """Complete design specification for a genre."""

    genre: str
    palette: Dict[str, str]
    hud: HUDLayout
    typography: TypographySpec

    def asset_prompts(self) -> List[str]:
        """Generate asset prompts for the genre.

        Returns a list of prompts suitable for text-to-image generators.
        """
        prompts = [
            f"Game background for {self.genre} genre, "
            f"colors: {self.palette['background']} and {self.palette['primary']}",
            f"Player ship sprite, {self.genre} style, "
            f"accent color {self.palette['accent']}",
            f"Obstacle sprite, {self.genre} theme, "
            f"secondary color {self.palette['secondary']}",
            f"UI panel, {self.genre} aesthetic, "
            f"highlight {self.palette['ui_highlight']}",
        ]
        return prompts


def get_design_spec(genre: str) -> DesignSpec:
    """Return a complete DesignSpec for a genre.

    Args:
        genre: One of the supported genres.

    Returns:
        DesignSpec instance.

    Raises:
        ValueError: If genre is not supported.
    """
    validate_genre(genre)
    return DesignSpec(
        genre=genre,
        palette=get_palette(genre),
        hud=get_hud_layout(genre),
        typography=get_typography(genre),
    )


# Self-validation on import (ensures all genres have complete specs)
if __name__ == "__main__":
    for g in ["space", "fantasy", "cyberpunk", "retro", "minimal"]:
        spec = get_design_spec(g)
        assert len(spec.palette) == 6
        assert spec.hud.score_position[0] >= 0.0
        assert spec.typography.base_size > 0
        print(f"Validated design spec for {g}")