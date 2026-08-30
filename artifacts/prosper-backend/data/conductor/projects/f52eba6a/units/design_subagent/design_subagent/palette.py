from dataclasses import dataclass
from typing import Dict
import hashlib

@dataclass(frozen=True)
class ColorPalette:
    primary: str
    secondary: str
    accent: str
    background: str
    foreground: str
    success: str
    warning: str
    danger: str

class PaletteGenerator:
    """Generates genre-aware color palettes."""

    _PALETTES: Dict[str, ColorPalette] = {
        "cyberpunk": ColorPalette(
            primary="#00f0ff",
            secondary="#ff00ff",
            accent="#ffff00",
            background="#0a0a0a",
            foreground="#e0e0e0",
            success="#00ff00",
            warning="#ffaa00",
            danger="#ff0000"
        ),
        "post-apocalyptic": ColorPalette(
            primary="#c0a080",
            secondary="#8b7355",
            accent="#ff6600",
            background="#1a1a1a",
            foreground="#d4c4a0",
            success="#6b8e23",
            warning="#ff8c00",
            danger="#b22222"
        ),
        "sci-fi": ColorPalette(
            primary="#00bfff",
            secondary="#7fffd4",
            accent="#ff4500",
            background="#000000",
            foreground="#ffffff",
            success="#32cd32",
            warning="#ffd700",
            danger="#ff0000"
        ),
        "storm_riders": ColorPalette(
            primary="#00e5ff",
            secondary="#ff6d00",
            accent="#ffea00",
            background="#0d1117",
            foreground="#c9d1d9",
            success="#3fb950",
            warning="#d29922",
            danger="#f85149"
        )
    }

    @classmethod
    def generate(cls, genre: str = "storm_riders") -> ColorPalette:
        """Return a palette for the given genre."""
        genre = genre.lower().strip()
        if genre not in cls._PALETTES:
            return cls._generate_from_seed(genre)
        return cls._PALETTES[genre]

    @classmethod
    def _generate_from_seed(cls, seed: str) -> ColorPalette:
        """Generate a deterministic palette from a seed string."""
        hash_digest = hashlib.sha256(seed.encode()).hexdigest()
        primary = "#" + hash_digest[0:6]
        secondary = "#" + hash_digest[6:12]
        accent = "#" + hash_digest[12:18]
        background = "#" + hash_digest[18:24]
        foreground = "#" + hash_digest[24:30]
        success = "#" + hash_digest[30:36]
        warning = "#" + hash_digest[36:42]
        danger = "#" + hash_digest[42:48]
        return ColorPalette(
            primary=primary,
            secondary=secondary,
            accent=accent,
            background=background,
            foreground=foreground,
            success=success,
            warning=warning,
            danger=danger
        )

    @classmethod
    def validate_genre(cls, genre: str) -> bool:
        """Check if a genre is supported or can be generated."""
        return isinstance(genre, str) and len(genre) > 0