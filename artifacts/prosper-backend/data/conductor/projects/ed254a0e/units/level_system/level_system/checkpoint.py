"""Checkpoint system for level progression."""
from dataclasses import dataclass, field


@dataclass
class Checkpoint:
    """A checkpoint in a level."""
    id: str
    x: float
    y: float
    active: bool = False

    def activate(self) -> None:
        self.active = True

    def deactivate(self) -> None:
        self.active = False

    def is_active(self) -> bool:
        return self.active