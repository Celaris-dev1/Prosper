from dataclasses import dataclass, field
from typing import List, Tuple, Optional

@dataclass(frozen=True)
class HUDElement:
    name: str
    position: Tuple[float, float]  # normalized (0-1) coordinates
    size: Tuple[float, float]      # normalized (0-1) size
    alignment: str = "top-left"
    visible: bool = True

@dataclass(frozen=True)
class HUDLayout:
    resolution: Tuple[int, int]
    elements: List[HUDElement] = field(default_factory=list)

    def get_element(self, name: str) -> Optional[HUDElement]:
        for elem in self.elements:
            if elem.name == name:
                return elem
        return None

class HUDLayoutGenerator:
    """Generates HUD layouts for different screen resolutions."""

    _BASE_RESOLUTION = (1920, 1080)
    _BASE_ELEMENTS = [
        HUDElement("health_bar", (0.02, 0.02), (0.2, 0.03), "top-left"),
        HUDElement("ammo_counter", (0.02, 0.07), (0.1, 0.02), "top-left"),
        HUDElement("minimap", (0.85, 0.02), (0.13, 0.2), "top-right"),
        HUDElement("objective_marker", (0.5, 0.02), (0.2, 0.02), "top-center"),
        HUDElement("ability_icons", (0.02, 0.85), (0.2, 0.1), "bottom-left"),
        HUDElement("score", (0.85, 0.85), (0.13, 0.05), "bottom-right"),
        HUDElement("interaction_prompt", (0.5, 0.8), (0.2, 0.02), "bottom-center"),
    ]

    @classmethod
    def generate(cls, resolution: Tuple[int, int]) -> HUDLayout:
        """Generate a HUD layout scaled to the given resolution."""
        if not isinstance(resolution, tuple) or len(resolution) != 2:
            raise ValueError("Resolution must be a tuple of (width, height)")
        width, height = resolution
        if width <= 0 or height <= 0:
            raise ValueError("Resolution dimensions must be positive")

        scale_x = width / cls._BASE_RESOLUTION[0]
        scale_y = height / cls._BASE_RESOLUTION[1]

        elements = []
        for base_elem in cls._BASE_ELEMENTS:
            pos = (base_elem.position[0] * scale_x, base_elem.position[1] * scale_y)
            size = (base_elem.size[0] * scale_x, base_elem.size[1] * scale_y)
            elements.append(HUDElement(
                name=base_elem.name,
                position=pos,
                size=size,
                alignment=base_elem.alignment,
                visible=base_elem.visible
            ))
        return HUDLayout(resolution=resolution, elements=elements)