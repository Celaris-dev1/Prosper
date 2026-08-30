"""
Player Controller module for Nebula Drift.

This module provides the core player control logic: movement, input handling,
animation state machine, and camera follow. It is designed to be used in a
server-authoritative simulation or as a reference for client-side Phaser code.
All classes are pure Python and have no external dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Callable, Dict, List, Optional, Tuple


class InputAction(Enum):
    """Enumeration of possible player input actions."""
    MOVE_LEFT = auto()
    MOVE_RIGHT = auto()
    MOVE_UP = auto()
    MOVE_DOWN = auto()
    SHOOT = auto()
    BOMB = auto()


class AnimationState(Enum):
    """Enumeration of player animation states."""
    IDLE = auto()
    MOVING = auto()
    SHOOTING = auto()
    BOMBING = auto()
    HIT = auto()


@dataclass
class InputState:
    """Represents the current state of all input actions."""
    left: bool = False
    right: bool = False
    up: bool = False
    down: bool = False
    shoot: bool = False
    bomb: bool = False

    def to_vector(self) -> Tuple[float, float]:
        """Convert input state to a normalized movement vector."""
        x = (1 if self.right else 0) - (1 if self.left else 0)
        y = (1 if self.down else 0) - (1 if self.up else 0)
        # Normalize diagonal movement
        if x != 0 and y != 0:
            norm = 0.7071067811865476  # 1/sqrt(2)
            x *= norm
            y *= norm
        return (x, y)


class InputHandler:
    """
    Handles raw input events and converts them to an InputState.
    Supports keyboard, mouse, and touch via callback registration.
    """

    def __init__(self) -> None:
        self._state = InputState()
        self._key_map: Dict[str, InputAction] = {
            "ArrowLeft": InputAction.MOVE_LEFT,
            "ArrowRight": InputAction.MOVE_RIGHT,
            "ArrowUp": InputAction.MOVE_UP,
            "ArrowDown": InputAction.MOVE_DOWN,
            "Space": InputAction.SHOOT,
            "KeyB": InputAction.BOMB,
        }
        self._action_handlers: Dict[InputAction, List[Callable[[bool], None]]] = {
            action: [] for action in InputAction
        }

    def register_action_handler(self, action: InputAction, handler: Callable[[bool], None]) -> None:
        """Register a callback for an input action. The callback receives a boolean indicating if the action is pressed."""
        if action not in self._action_handlers:
            raise ValueError(f"Unknown action: {action}")
        self._action_handlers[action].append(handler)

    def handle_key_event(self, key: str, is_down: bool) -> None:
        """
        Process a keyboard event.
        :param key: The key identifier (e.g., 'ArrowLeft', 'Space').
        :param is_down: True if key is pressed, False if released.
        """
        if key not in self._key_map:
            return  # Ignore unknown keys
        action = self._key_map[key]
        self._set_action(action, is_down)

    def handle_pointer_event(self, x: float, y: float, is_down: bool) -> None:
        """
        Process a pointer (mouse/touch) event.
        For simplicity, pointer down triggers SHOOT, pointer up releases it.
        """
        self._set_action(InputAction.SHOOT, is_down)

    def _set_action(self, action: InputAction, is_down: bool) -> None:
        """Update the internal state and notify handlers."""
        if action == InputAction.MOVE_LEFT:
            self._state.left = is_down
        elif action == InputAction.MOVE_RIGHT:
            self._state.right = is_down
        elif action == InputAction.MOVE_UP:
            self._state.up = is_down
        elif action == InputAction.MOVE_DOWN:
            self._state.down = is_down
        elif action == InputAction.SHOOT:
            self._state.shoot = is_down
        elif action == InputAction.BOMB:
            self._state.bomb = is_down
        else:
            raise ValueError(f"Unhandled action: {action}")

        for handler in self._action_handlers[action]:
            handler(is_down)

    def get_state(self) -> InputState:
        """Return a copy of the current input state."""
        return InputState(
            left=self._state.left,
            right=self._state.right,
            up=self._state.up,
            down=self._state.down,
            shoot=self._state.shoot,
            bomb=self._state.bomb,
        )


class AnimationFSM:
    """
    Finite state machine for player animations.
    Transitions are based on input state and events.
    """

    def __init__(self) -> None:
        self._state = AnimationState.IDLE
        self._transition_callbacks: Dict[AnimationState, List[Callable[[AnimationState], None]]] = {
            state: [] for state in AnimationState
        }

    def register_transition_callback(self, state: AnimationState, callback: Callable[[AnimationState], None]) -> None:
        """Register a callback that fires when entering the given state."""
        if state not in self._transition_callbacks:
            raise ValueError(f"Unknown state: {state}")
        self._transition_callbacks[state].append(callback)

    def update(self, input_state: InputState, is_hit: bool = False) -> None:
        """
        Update the FSM based on current input and hit status.
        Priority: HIT > BOMBING > SHOOTING > MOVING > IDLE.
        """
        new_state = self._state

        if is_hit:
            new_state = AnimationState.HIT
        elif input_state.bomb:
            new_state = AnimationState.BOMBING
        elif input_state.shoot:
            new_state = AnimationState.SHOOTING
        elif input_state.left or input_state.right or input_state.up or input_state.down:
            new_state = AnimationState.MOVING
        else:
            new_state = AnimationState.IDLE

        if new_state != self._state:
            old_state = self._state
            self._state = new_state
            for callback in self._transition_callbacks[new_state]:
                callback(old_state)

    def get_state(self) -> AnimationState:
        """Return the current animation state."""
        return self._state


@dataclass
class CameraFollow:
    """
    Camera follow logic with smooth interpolation.
    The camera target is the player position, but the camera position
    lags behind using a lerp factor.
    """

    camera_position: Tuple[float, float] = (0.0, 0.0)
    lerp_factor: float = 0.1
    offset: Tuple[float, float] = (0.0, 0.0)

    def update(self, target_position: Tuple[float, float], delta_time: float) -> None:
        """
        Update camera position toward the target.
        :param target_position: The player's (x, y) position.
        :param delta_time: Time since last update in seconds.
        """
        # Apply offset to target
        desired_x = target_position[0] + self.offset[0]
        desired_y = target_position[1] + self.offset[1]

        # Exponential smoothing based on delta_time
        alpha = 1.0 - (1.0 - self.lerp_factor) ** (delta_time * 60.0)
        new_x = self.camera_position[0] + (desired_x - self.camera_position[0]) * alpha
        new_y = self.camera_position[1] + (desired_y - self.camera_position[1]) * alpha
        self.camera_position = (new_x, new_y)

    def snap_to(self, target_position: Tuple[float, float]) -> None:
        """Instantly move camera to target (with offset)."""
        self.camera_position = (
            target_position[0] + self.offset[0],
            target_position[1] + self.offset[1],
        )


class PlayerController:
    """
    Main player controller that ties together input, movement, animation, and camera.
    """

    def __init__(
        self,
        initial_position: Tuple[float, float] = (0.0, 0.0),
        speed: float = 300.0,
        camera: Optional[CameraFollow] = None,
    ) -> None:
        self.position: Tuple[float, float] = initial_position
        self.velocity: Tuple[float, float] = (0.0, 0.0)
        self.speed = speed
        self.input_handler = InputHandler()
        self.animation_fsm = AnimationFSM()
        self.camera = camera if camera is not None else CameraFollow()
        self.is_hit = False

        # Bind input actions to animation updates
        self.input_handler.register_action_handler(
            InputAction.SHOOT,
            lambda _: self._on_input_changed(),
        )
        self.input_handler.register_action_handler(
            InputAction.BOMB,
            lambda _: self._on_input_changed(),
        )
        # Movement actions also trigger animation updates
        for action in (InputAction.MOVE_LEFT, InputAction.MOVE_RIGHT,
                       InputAction.MOVE_UP, InputAction.MOVE_DOWN):
            self.input_handler.register_action_handler(action, lambda _: self._on_input_changed())

    def _on_input_changed(self) -> None:
        """Callback when input changes; updates animation FSM."""
        self.animation_fsm.update(self.input_handler.get_state(), self.is_hit)

    def update(self, delta_time: float) -> None:
        """
        Update player position, velocity, animation, and camera.
        :param delta_time: Time since last update in seconds.
        """
        input_state = self.input_handler.get_state()
        move_vector = input_state.to_vector()

        # Update velocity
        self.velocity = (move_vector[0] * self.speed, move_vector[1] * self.speed)

        # Update position
        new_x = self.position[0] + self.velocity[0] * delta_time
        new_y = self.position[1] + self.velocity[1] * delta_time
        self.position = (new_x, new_y)

        # Update animation FSM
        self.animation_fsm.update(input_state, self.is_hit)

        # Update camera
        self.camera.update(self.position, delta_time)

    def set_hit(self, hit: bool) -> None:
        """Set the hit status (e.g., when player takes damage)."""
        self.is_hit = hit
        self.animation_fsm.update(self.input_handler.get_state(), hit)

    def reset(self, position: Tuple[float, float]) -> None:
        """Reset player to a given position and clear state."""
        self.position = position
        self.velocity = (0.0, 0.0)
        self.is_hit = False
        self.camera.snap_to(position)
        self.animation_fsm.update(self.input_handler.get_state(), False)