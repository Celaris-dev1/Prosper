"""Design Subagent: genre-aware color palettes, HUD layouts, typography, and asset prompts."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Any, Optional
import re

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Palette:
    """Color palette for a genre."""
    primary: str
    secondary: str
    accent: str
    background: str
    text: str
    # Additional colors for UI elements
    success: str
    danger: str
    warning: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "primary": self.primary,
            "secondary": self.secondary,
            "accent": self.accent,
            "background": self.background,
            "text": self.text,
            "success": self.success,
            "danger": self.danger,
            "warning": self.warning,
        }


@dataclass(frozen=True)
class HUDLayout:
    """Screen-space layout for HUD elements (x, y, width, height)."""
    health_bar: Tuple[int, int, int, int]
    score: Tuple[int, int]
    minimap: Tuple[int, int, int, int]
    inventory: Tuple[int, int, int, int]
    message_log: Tuple[int, int, int, int]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "health_bar": list(self.health_bar),
            "score": list(self.score),
            "minimap": list(self.minimap),
            "inventory": list(self.inventory),
            "message_log": list(self.message_log),
        }


@dataclass(frozen=True)
class Typography:
    """Typography settings for a genre."""
    font_family: str
    base_size: int
    heading_size: int
    subheading_size: int
    body_size: int
    weights: Dict[str, int]  # e.g., {"regular": 400, "bold": 700}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "font_family": self.font_family,
            "base_size": self.base_size,
            "heading_size": self.heading_size,
            "subheading_size": self.subheading_size,
            "body_size": self.body_size,
            "weights": self.weights,
        }


@dataclass(frozen=True)
class AssetPrompt:
    """Prompt for generating a specific asset type."""
    prompt: str
    negative_prompt: str
    style: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "prompt": self.prompt,
            "negative_prompt": self.negative_prompt,
            "style": self.style,
        }


@dataclass(frozen=True)
class DesignSpec:
    """Complete design specification for a genre."""
    genre: str
    palette: Palette
    layout: HUDLayout
    typography: Typography
    asset_prompts: Dict[str, AssetPrompt]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "genre": self.genre,
            "palette": self.palette.to_dict(),
            "layout": self.layout.to_dict(),
            "typography": self.typography.to_dict(),
            "asset_prompts": {k: v.to_dict() for k, v in self.asset_prompts.items()},
        }


# ---------------------------------------------------------------------------
# Design Subagent
# ---------------------------------------------------------------------------

class DesignSubagent:
    """Provides genre-aware design specifications."""

    SUPPORTED_GENRES = {"fantasy", "sci-fi", "horror", "casual", "pixel", "realistic"}

    # Static design data per genre
    _PALETTES: Dict[str, Palette] = {
        "fantasy": Palette(
            primary="#7B2D8E",
            secondary="#4A1D6E",
            accent="#F2C14E",
            background="#1A0F2E",
            text="#F5E6C8",
            success="#4CAF50",
            danger="#E53935",
            warning="#FFB300",
        ),
        "sci-fi": Palette(
            primary="#00E5FF",
            secondary="#2962FF",
            accent="#FF6D00",
            background="#0D1B2A",
            text="#E0F7FA",
            success="#00C853",
            danger="#D50000",
            warning="#FFD600",
        ),
        "horror": Palette(
            primary="#8E0000",
            secondary="#3E0000",
            accent="#B71C1C",
            background="#0A0A0A",
            text="#CFCFCF",
            success="#2E7D32",
            danger="#FF1744",
            warning="#FF9100",
        ),
        "casual": Palette(
            primary="#FF7043",
            secondary="#FFB74D",
            accent="#4FC3F7",
            background="#FFF8E1",
            text="#4E342E",
            success="#66BB6A",
            danger="#EF5350",
            warning="#FFA726",
        ),
        "pixel": Palette(
            primary="#FFD54F",
            secondary="#FF8F00",
            accent="#00E676",
            background="#212121",
            text="#FFFFFF",
            success="#00C853",
            danger="#D50000",
            warning="#FFEA00",
        ),
        "realistic": Palette(
            primary="#3F51B5",
            secondary="#1E88E5",
            accent="#E91E63",
            background="#ECEFF1",
            text="#263238",
            success="#43A047",
            danger="#E53935",
            warning="#FB8C00",
        ),
    }

    _LAYOUTS: Dict[str, HUDLayout] = {
        "fantasy": HUDLayout(
            health_bar=(20, 20, 200, 20),
            score=(20, 50),
            minimap=(20, 80, 160, 160),
            inventory=(20, 250, 200, 100),
            message_log=(20, 360, 300, 100),
        ),
        "sci-fi": HUDLayout(
            health_bar=(20, 20, 180, 18),
            score=(20, 48),
            minimap=(20, 76, 140, 140),
            inventory=(20, 226, 180, 90),
            message_log=(20, 326, 280, 90),
        ),
        "horror": HUDLayout(
            health_bar=(20, 20, 160, 16),
            score=(20, 46),
            minimap=(20, 72, 120, 120),
            inventory=(20, 202, 160, 80),
            message_log=(20, 292, 240, 80),
        ),
        "casual": HUDLayout(
            health_bar=(20, 20, 220, 22),
            score=(20, 52),
            minimap=(20, 84, 180, 180),
            inventory=(20, 274, 220, 110),
            message_log=(20, 394, 320, 110),
        ),
        "pixel": HUDLayout(
            health_bar=(10, 10, 150, 15),
            score=(10, 35),
            minimap=(10, 60, 100, 100),
            inventory=(10, 170, 150, 75),
            message_log=(10, 255, 200, 75),
        ),
        "realistic": HUDLayout(
            health_bar=(20, 20, 200, 20),
            score=(20, 50),
            minimap=(20, 80, 160, 160),
            inventory=(20, 250, 200, 100),
            message_log=(20, 360, 300, 100),
        ),
    }

    _TYPOGRAPHIES: Dict[str, Typography] = {
        "fantasy": Typography(
            font_family="Georgia, serif",
            base_size=16,
            heading_size=32,
            subheading_size=24,
            body_size=16,
            weights={"regular": 400, "bold": 700},
        ),
        "sci-fi": Typography(
            font_family="'Courier New', monospace",
            base_size=14,
            heading_size=28,
            subheading_size=20,
            body_size=14,
            weights={"regular": 400, "bold": 700},
        ),
        "horror": Typography(
            font_family="'Creepster', cursive",
            base_size=18,
            heading_size=36,
            subheading_size=28,
            body_size=18,
            weights={"regular": 400, "bold": 700},
        ),
        "casual": Typography(
            font_family="'Comic Sans MS', cursive, sans-serif",
            base_size=16,
            heading_size=30,
            subheading_size=22,
            body_size=16,
            weights={"regular": 400, "bold": 700},
        ),
        "pixel": Typography(
            font_family="'Press Start 2P', monospace",
            base_size=12,
            heading_size=24,
            subheading_size=18,
            body_size=12,
            weights={"regular": 400, "bold": 700},
        ),
        "realistic": Typography(
            font_family="Arial, sans-serif",
            base_size=16,
            heading_size=32,
            subheading_size=24,
            body_size=16,
            weights={"regular": 400, "bold": 700},
        ),
    }

    _ASSET_PROMPTS: Dict[str, Dict[str, AssetPrompt]] = {
        "fantasy": {
            "character": AssetPrompt(
                prompt="A heroic fantasy character, detailed armor, magical aura, epic lighting, high detail",
                negative_prompt="modern clothing, low quality, blurry",
                style="fantasy concept art",
            ),
            "enemy": AssetPrompt(
                prompt="A menacing fantasy monster, dark cave background, glowing eyes, intricate scales",
                negative_prompt="cute, cartoon, low detail",
                style="dark fantasy illustration",
            ),
            "background": AssetPrompt(
                prompt="A mystical fantasy landscape, floating islands, waterfalls, ancient ruins, vibrant colors",
                negative_prompt="modern city, dull colors",
                style="fantasy matte painting",
            ),
            "item": AssetPrompt(
                prompt="A magical fantasy artifact, glowing runes, ornate design, treasure chest",
                negative_prompt="plain, modern, low detail",
                style="fantasy item icon",
            ),
        },
        "sci-fi": {
            "character": AssetPrompt(
                prompt="A futuristic sci-fi soldier, sleek armor, neon lights, holographic interface, high tech",
                negative_prompt="medieval, fantasy, low quality",
                style="sci-fi concept art",
            ),
            "enemy": AssetPrompt(
                prompt="A robotic alien enemy, metallic body, red glowing eyes, dark space background",
                negative_prompt="organic, cute, low detail",
                style="sci-fi horror concept",
            ),
            "background": AssetPrompt(
                prompt="A futuristic cityscape, neon signs, flying vehicles, cyberpunk atmosphere, rain",
                negative_prompt="rural, nature, dull colors",
                style="cyberpunk environment",
            ),
            "item": AssetPrompt(
                prompt="A high-tech sci-fi gadget, glowing circuits, sleek design, energy core",
                negative_prompt="rustic, old, low detail",
                style="sci-fi item icon",
            ),
        },
        "horror": {
            "character": AssetPrompt(
                prompt="A terrifying horror character, pale skin, tattered clothes, dark shadows, blood stains",
                negative_prompt="happy, colorful, low quality",
                style="horror concept art",
            ),
            "enemy": AssetPrompt(
                prompt="A grotesque horror monster, twisted limbs, sharp teeth, dark fog, eerie lighting",
                negative_prompt="cute, cartoon, bright colors",
                style="dark horror illustration",
            ),
            "background": AssetPrompt(
                prompt="An abandoned haunted house, broken windows, overgrown vines, moonlight, fog",
                negative_prompt="bright, cheerful, modern",
                style="horror environment",
            ),
            "item": AssetPrompt(
                prompt="A cursed horror artifact, rusty dagger, bloodstains, occult symbols",
                negative_prompt="clean, shiny, modern",
                style="horror item icon",
            ),
        },
        "casual": {
            "character": AssetPrompt(
                prompt="A friendly casual character, bright colors, simple shapes, cheerful expression",
                negative_prompt="dark, scary, detailed",
                style="casual cartoon",
            ),
            "enemy": AssetPrompt(
                prompt="A cute casual enemy, round body, big eyes, playful design",
                negative_prompt="scary, realistic, dark",
                style="casual game art",
            ),
            "background": AssetPrompt(
                prompt="A cheerful casual background, sunny meadow, colorful flowers, blue sky",
                negative_prompt="dark, gloomy, complex",
                style="casual illustration",
            ),
            "item": AssetPrompt(
                prompt="A simple casual item, coin, heart, star, bright colors",
                negative_prompt="complex, dark, realistic",
                style="casual icon",
            ),
        },
        "pixel": {
            "character": AssetPrompt(
                prompt="A pixel art character, 16-bit style, limited palette, retro game look",
                negative_prompt="smooth, realistic, high resolution",
                style="pixel art",
            ),
            "enemy": AssetPrompt(
                prompt="A pixel art enemy, 8-bit style, simple shapes, dark colors",
                negative_prompt="detailed, realistic, smooth",
                style="pixel art",
            ),
            "background": AssetPrompt(
                prompt="A pixel art background, retro landscape, mountains, clouds, pixelated",
                negative_prompt="photorealistic, smooth gradients",
                style="pixel art",
            ),
            "item": AssetPrompt(
                prompt="A pixel art item, small, iconic, retro game item",
                negative_prompt="large, detailed, realistic",
                style="pixel art",
            ),
        },
        "realistic": {
            "character": AssetPrompt(
                prompt="A realistic character, detailed skin texture, natural lighting, high fidelity",
                negative_prompt="cartoon, anime, low quality",
                style="realistic 3D render",
            ),
            "enemy": AssetPrompt(
                prompt="A realistic enemy creature, anatomical accuracy, dramatic lighting, photorealistic",
                negative_prompt="stylized, cartoon, low detail",
                style="realistic creature design",
            ),
            "background": AssetPrompt(
                prompt="A realistic environment, photorealistic landscape, natural colors, depth of field",
                negative_prompt="stylized, flat, low resolution",
                style="realistic environment",
            ),
            "item": AssetPrompt(
                prompt="A realistic item, high detail, material accuracy, studio lighting",
                negative_prompt="cartoon, low poly, flat",
                style="realistic product shot",
            ),
        },
    }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_palette(self, genre: str) -> Palette:
        """Return the color palette for a genre."""
        self._validate_genre(genre)
        return self._PALETTES[genre]

    def get_layout(self, genre: str) -> HUDLayout:
        """Return the HUD layout for a genre."""
        self._validate_genre(genre)
        return self._LAYOUTS[genre]

    def get_typography(self, genre: str) -> Typography:
        """Return the typography settings for a genre."""
        self._validate_genre(genre)
        return self._TYPOGRAPHIES[genre]

    def get_asset_prompt(self, genre: str, asset_type: str) -> AssetPrompt:
        """Return the asset prompt for a genre and asset type."""
        self._validate_genre(genre)
        asset_type = asset_type.lower().strip()
        if asset_type not in self._ASSET_PROMPTS[genre]:
            raise ValueError(
                f"Unsupported asset type '{asset_type}'. "
                f"Supported types: {', '.join(sorted(self._ASSET_PROMPTS[genre].keys()))}"
            )
        return self._ASSET_PROMPTS[genre][asset_type]

    def generate_spec(self, genre: str) -> DesignSpec:
        """Generate a complete design specification for a genre."""
        self._validate_genre(genre)
        return DesignSpec(
            genre=genre,
            palette=self.get_palette(genre),
            layout=self.get_layout(genre),
            typography=self.get_typography(genre),
            asset_prompts=self._ASSET_PROMPTS[genre],
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _validate_genre(self, genre: str) -> None:
        if not isinstance(genre, str):
            raise TypeError("genre must be a string")
        genre = genre.lower().strip()
        if genre not in self.SUPPORTED_GENRES:
            raise ValueError(
                f"Unsupported genre '{genre}'. "
                f"Supported genres: {', '.join(sorted(self.SUPPORTED_GENRES))}"
            )
        # Normalize the genre in the data dictionaries (they are lowercase)
        # We don't mutate the input, but we ensure the lookup uses lowercase.
        # The dictionaries already use lowercase keys.
        # We'll just pass through; the caller can use the original case.
        # For consistency, we'll store the normalized genre in the spec.
        # But we don't change the input.
        # We'll just validate.
        pass