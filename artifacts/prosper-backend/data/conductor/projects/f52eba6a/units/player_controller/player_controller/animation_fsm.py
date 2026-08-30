"""
Finite state machine for player animation states.
States: IDLE, MOVE, SHOOT, SLAM, DASH.
Transitions based on input and movement.
"""

from enum import Enum, auto
from typing import Optional


class PlayerState(Enum):
    IDLE = auto()
    MOVE = auto()
    SHOOT = auto()
    SLAM = auto()
    DASH = auto()


class AnimationFSM:
    """
    Manages the current animation state and transitions.
    Emits state change events via a callback.
    """

    def __init__(self, on_state_change=None):
        self.current_state = PlayerState.IDLE
        self._on_state_change = on_state_change

    def set_state(self, new_state: PlayerState) -> None:
        """Set the state, firing callback if changed."""
        if new_state != self.current_state:
            old_state = self.current_state
            self.current_state = new_state
            if self._on_state_change:
                self._on_state_change(old_state, new_state)

    def update(self, move_vector, is_shooting: bool, is_slamming: bool, is_dashing: bool) -> None:
        """
        Determine the next state based on current inputs.
        Priority: DASH > SLAM > SHOOT > MOVE > IDLE.
        """
        if is_dashing:
            self.set_state(PlayerState.DASH)
        elif is_slamming:
            self.set_state(PlayerState.SLAM)
        elif is_shooting:
            self.set_state(PlayerState.SHOOT)
        elif move_vector != (0.0, 0.0):
            self.set_state(PlayerState.MOVE)
        else:
            self.set_state(PlayerState.IDLE)

    def get_state(self) -> PlayerState:
        return self.current_state