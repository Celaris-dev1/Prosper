"""Genre-aware color palettes for Nebula Drift."""

from typing import Dict, List, Tuple

# Color as (R, G, B) tuple, 0-255
Color = Tuple[int, int, int]

class Palette:
    """A color palette with named colors and a background."""
    def __init__(self, name: str, background: Color, primary: Color, secondary: Color, accent: Color, enemy: Color, player: Color, ui: Color):
        self.name = name
        self.background = background
        self.primary = primary
        self.secondary = secondary
        self.accent = accent
        self.enemy = enemy
        self.player = player
        self.ui = ui

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "background": self.background,
            "primary": self.primary,
            "secondary": self.secondary,
            "accent": self.accent,
            "enemy": self.enemy,
            "player": self.player,
            "ui": self.ui,
        }

# Predefined palettes
PALETTES: Dict[str, Palette] = {
    "neon": Palette(
        name="neon",
        background=(10, 10, 30),
        primary=(0, 255, 255),      # cyan
        secondary=(255, 0, 255),    # magenta
        accent=(255, 255, 0),       # yellow
        enemy=(255, 0, 0),          # red
        player=(0, 255, 0),         # green
        ui=(255, 255, 255),         # white
    ),
    "retro": Palette(
        name="retro",
        background=(0, 0, 0),
        primary=(0, 255, 0),        # green
        secondary=(255, 255, 0),    # yellow
        accent=(0, 255, 255),       # cyan
        enemy=(255, 0, 0),          # red
        player=(0, 255, 0),         # green (same as primary? maybe different)
        ui=(255, 255, 255),
    ),
    "dark": Palette(
        name="dark",
        background=(20, 20, 20),
        primary=(200, 200, 200),
        secondary=(150, 150, 150),
        accent=(255, 100, 0),
        enemy=(255, 50, 50),
        player=(50, 255, 50),
        ui=(255, 255, 255),
    ),
}

def get_palette(name: str) -> Palette:
    """Return a palette by name, raising KeyError if not found."""
    if name not in PALETTES:
        raise KeyError(f"Unknown palette: {name}")
    return PALETTES[name]

def list_palettes() -> List[str]:
    """Return list of available palette names."""
    return list(PALETTES.keys())