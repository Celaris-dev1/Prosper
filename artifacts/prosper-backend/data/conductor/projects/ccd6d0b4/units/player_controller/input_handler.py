"""
Input handler for the player controller.
Processes input events and maintains a movement vector and action flags.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Tuple


class InputType(Enum):
    """Types of input events."""
    KEY_DOWN = "key_down"
    KEY_UP = "key_up"
    MOUSE_DOWN = "mouse_down"
    MOUSE_UP = "mouse_up"
    TOUCH_START = "touch_start"
    TOUCH_END = "touch_end"


@dataclass(frozen=True)
class InputEvent:
    """A single input event."""
    type: InputType
    key: str = ""
    x: float = 0.0
    y: float = 0.0


@dataclass
class InputHandler:
    """
    Accumulates input state and provides a movement vector and action flags.
    """
    _keys_pressed: set = field(default_factory=set)
    _mouse_down: bool = False
    _touch_active: bool = False
    _firing: bool = False
    _bombing: bool = False
    _event_queue: List[InputEvent] = field(default_factory=list)

    def process_event(self, event: InputEvent) -> None:
        """Validate and apply an input event."""
        if not isinstance(event, InputEvent):
            raise TypeError("event must be an InputEvent")
        self._event_queue.append(event)
        self._apply_event(event)

    def _apply_event(self, event: InputEvent) -> None:
        """Apply a single event to internal state."""
        if event.type == InputType.KEY_DOWN:
            self._keys_pressed.add(event.key)
            if event.key == "space":
                self._firing = True
            elif event.key == "b":
                self._bombing = True
        elif event.type == InputType.KEY_UP:
            self._keys_pressed.discard(event.key)
            if event.key == "space":
                self._firing = False
            elif event.key == "b":
                self._bombing = False
        elif event.type == InputType.MOUSE_DOWN:
            self._mouse_down = True
            self._firing = True
        elif event.type == InputType.MOUSE_UP:
            self._mouse_down = False
            self._firing = False
        elif event.type == InputType.TOUCH_START:
            self._touch_active = True
            self._firing = True
        elif event.type == InputType.TOUCH_END:
            self._touch_active = False
            self._firing = False
        else:
            raise ValueError(f"Unsupported input type: {event.type}")

    def get_movement_vector(self) -> Tuple[float, float]:
        """
        Return a normalized movement vector based on currently pressed keys.
        """
        x = 0.0
        y = 0.0
        if "left" in self._keys_pressed or "a" in self._keys_pressed:
            x -= 1.0
        if "right" in self._keys_pressed or "d" in self._keys_pressed:
            x += 1.0
        if "up" in self._keys_pressed or "w" in self._keys_pressed:
            y -= 1.0
        if "down" in self._keys_pressed or "s" in self._keys_pressed:
            y += 1.0

        # Normalize if not zero
        length = (x * x + y * y) ** 0.5
        if length > 0:
            x /= length
            y /= length
        return (x, y)

    def is_firing(self) -> bool:
        """Return True if the player is firing."""
        return self._firing

    def is_bombing(self) -> bool:
        """Return True if the player is bombing."""
        return self._bombing

    def clear_events(self) -> None:
        """Clear the event queue (call after processing)."""
        self._event_queue.clear()