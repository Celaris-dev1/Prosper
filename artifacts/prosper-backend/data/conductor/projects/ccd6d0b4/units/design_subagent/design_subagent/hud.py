"""HUD layout definitions for Nebula Drift."""

from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field

@dataclass(frozen=True)
class HUDComponent:
    """A HUD component with position and size (relative to screen)."""
    name: str
    x: float  # 0.0 to 1.0 (left to right)
    y: float  # 0.0 to 1.0 (top to bottom)
    width: float  # relative width
    height: float  # relative height
    anchor: str = "top-left"  # anchor point: top-left, top-right, bottom-left, bottom-right, center
    color: Optional[Tuple[int, int, int]] = None  # override palette color

@dataclass(frozen=True)
class HUDLayout:
    """Full HUD layout."""
    version: str
    components: List[HUDComponent] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "version": self.version,
            "components": [c.__dict__ for c in self.components],
        }

# Default layout
DEFAULT_LAYOUT = HUDLayout(
    version="1.0",
    components=[
        HUDComponent("health_bar", 0.02, 0.02, 0.2, 0.03, anchor="top-left"),
        HUDComponent("score", 0.5, 0.02, 0.2, 0.05, anchor="top-center"),
        HUDComponent("bombs", 0.98, 0.02, 0.1, 0.05, anchor="top-right"),
        HUDComponent("wave", 0.02, 0.95, 0.2, 0.05, anchor="bottom-left"),
        HUDComponent("boss_health", 0.5, 0.1, 0.4, 0.03, anchor="top-center"),
    ],
)

def get_default_layout() -> HUDLayout:
    """Return the default HUD layout."""
    return DEFAULT_LAYOUT