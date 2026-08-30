from typing import Dict, Set
from .vector import Vector3

class InputHandler:
    """Processes raw input states and computes movement direction."""
    def __init__(self):
        self._keys: Set[str] = set()
        self._jump_pressed = False

    def update(self, input_state: Dict[str, bool]):
        """Update the current input state from a dictionary of key->bool."""
        # Validate input keys
        allowed_keys = {"forward", "backward", "left", "right", "jump"}
        for key in input_state:
            if key not in allowed_keys:
                raise ValueError(f"Invalid input key: {key}")
        # Clear previous state
        self._keys.clear()
        self._jump_pressed = False
        for key, pressed in input_state.items():
            if pressed:
                if key == "jump":
                    self._jump_pressed = True
                else:
                    self._keys.add(key)

    def get_move_direction(self) -> Vector3:
        """Compute the movement direction based on held keys."""
        direction = Vector3()
        if "forward" in self._keys:
            direction.z -= 1  # Roblox forward is -Z
        if "backward" in self._keys:
            direction.z += 1
        if "left" in self._keys:
            direction.x -= 1
        if "right" in self._keys:
            direction.x += 1
        return direction

    def is_jump_pressed(self) -> bool:
        return self._jump_pressed