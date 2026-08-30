from dataclasses import dataclass
from typing import Dict, List, Any

@dataclass(frozen=True)
class DesignSpec:
    color_palette: Dict[str, str]
    hud_layout: Dict[str, Any]
    typography: Dict[str, Any]
    asset_prompts: List[str]

_SPECS = {
    "space": DesignSpec(
        color_palette={
            "background": "#0b0c10",
            "primary": "#45a29e",
            "secondary": "#66fcf1",
            "accent": "#c5c6c7",
            "text": "#ffffff",
        },
        hud_layout={
            "score": {"position": "top-left", "font_size": 24},
            "health": {"position": "top-right", "font_size": 20},
            "message": {"position": "center", "font_size": 32},
        },
        typography={
            "font_family": "Orbitron, sans-serif",
            "title_size": 48,
            "body_size": 16,
        },
        asset_prompts=[
            "spaceship player sprite, side view, neon cyan accents",
            "asteroid obstacle, dark rock with glowing edges",
            "starfield background, parallax layers",
        ],
    ),
    "cyberpunk": DesignSpec(
        color_palette={
            "background": "#0d0221",
            "primary": "#ff2a6d",
            "secondary": "#05d9e8",
            "accent": "#d1f7ff",
            "text": "#f0f0f0",
        },
        hud_layout={
            "score": {"position": "top-left", "font_size": 28},
            "health": {"position": "top-right", "font_size": 24},
            "message": {"position": "center", "font_size": 36},
        },
        typography={
            "font_family": "Rajdhani, sans-serif",
            "title_size": 56,
            "body_size": 18,
        },
        asset_prompts=[
            "cyberpunk player ship, neon pink and cyan",
            "digital glitch obstacle, holographic",
            "neon city skyline background",
        ],
    ),
    "fantasy": DesignSpec(
        color_palette={
            "background": "#1a1a2e",
            "primary": "#e94560",
            "secondary": "#0f3460",
            "accent": "#f5c518",
            "text": "#ffffff",
        },
        hud_layout={
            "score": {"position": "top-left", "font_size": 26},
            "health": {"position": "top-right", "font_size": 22},
            "message": {"position": "center", "font_size": 34},
        },
        typography={
            "font_family": "Cinzel, serif",
            "title_size": 52,
            "body_size": 17,
        },
        asset_prompts=[
            "fantasy dragon player, side view, golden scales",
            "magic orb obstacle, glowing purple",
            "enchanted forest background",
        ],
    ),
}

DEFAULT_GENRE = "space"

def get_design_spec(genre: str = DEFAULT_GENRE) -> DesignSpec:
    """Return the design spec for the given genre."""
    if not isinstance(genre, str):
        raise TypeError("genre must be a string")
    genre = genre.lower().strip()
    if genre not in _SPECS:
        raise ValueError(f"Unknown genre: {genre}. Available: {list(_SPECS.keys())}")
    return _SPECS[genre]

def list_genres() -> List[str]:
    """Return list of supported genres."""
    return list(_SPECS.keys())