"""Player animation state definitions."""
from enum import Enum, auto

class PlayerState(Enum):
    IDLE = auto()
    RUN = auto()
    JUMP = auto()
    FALL = auto()
    WALL_SLIDE = auto()
    DOUBLE_JUMP = auto()