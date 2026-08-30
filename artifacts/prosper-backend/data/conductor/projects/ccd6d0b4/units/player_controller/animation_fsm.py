"""
Animation state machine for the player ship.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class AnimationState(Enum):
    """Possible animation states."""
    IDLE = auto()
    MOVING = auto()
    FIRING = auto()
    BOMBING = auto()


@dataclass
class AnimationFSM:
    """
    Simple finite state machine for player animations.
    Transitions are based on movement, firing, and bombing flags.
    """
    current_state: AnimationState = AnimationState.IDLE
    _time_in_state: float = 0.0

    def update(self, dt: float, is_firing: bool, is_bombing: bool) -> None:
        """
        Advance the FSM. dt must be positive.
        """
        if not isinstance(dt, (int, float)) or dt <= 0:
            raise ValueError("dt must be a positive number")

        self._time_in_state += dt

        # Determine desired state based on flags
        if is_bombing:
            desired = AnimationState.BOMBING
        elif is_firing:
            desired = AnimationState.FIRING
        elif self._moving():
            desired = AnimationState.MOVING
        else:
            desired = AnimationState.IDLE

        if desired != self.current_state:
            self.current_state = desired
            self._time_in_state = 0.0

    def _moving(self) -> bool:
        """
        Placeholder: in a real implementation this would check velocity.
        For now, we assume movement is determined externally.
        """
        # This method is overridden by the controller; we'll keep it simple.
        return False

    def set_moving(self, moving: bool) -> None:
        """Set the moving flag (used by the controller)."""
        self._moving_flag = moving

    def _moving_flag(self) -> bool:
        """Internal flag for movement."""
        return getattr(self, "_moving_flag", False)