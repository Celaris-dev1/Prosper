"""Typography definitions for Nebula Drift."""

from typing import Dict, List, Tuple
from dataclasses import dataclass

@dataclass(frozen=True)
class FontStyle:
    """A font style definition."""
    name: str
    family: str
    size: int
    weight: str  # normal, bold, etc.
    color: Tuple[int, int, int]  # RGB
    letter_spacing: float = 0.0

@dataclass(frozen=True)
class Typography:
    """Typography set for the game."""
    version: str
    styles: Dict[str, FontStyle]  # key: role (e.g., "title", "body", "hud")

    def to_dict(self) -> Dict[str, object]:
        return {
            "version": self.version,
            "styles": {k: v.__dict__ for k, v in self.styles.items()},
        }

DEFAULT_TYPOGRAPHY = Typography(
    version="1.0",
    styles={
        "title": FontStyle("title", "Orbitron", 48, "bold", (255, 255, 255), 2.0),
        "subtitle": FontStyle("subtitle", "Orbitron", 24, "normal", (200, 200, 200), 1.0),
        "body": FontStyle("body", "Roboto", 16, "normal", (255, 255, 255), 0.5),
        "hud": FontStyle("hud", "Roboto Mono", 14, "bold", (255, 255, 255), 0.0),
        "button": FontStyle("button", "Orbitron", 20, "bold", (0, 255, 255), 1.0),
    },
)

def get_default_typography() -> Typography:
    """Return the default typography set."""
    return DEFAULT_TYPOGRAPHY