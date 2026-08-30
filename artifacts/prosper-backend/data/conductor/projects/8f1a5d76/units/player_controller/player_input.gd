class_name PlayerInput
extends Node

## Handles player input for movement.
## Uses the Input singleton to read action values.

func get_movement_vector() -> Vector2:
    var input_vector := Vector2.ZERO
    input_vector.x = Input.get_axis("move_left", "move_right")
    input_vector.y = Input.get_axis("move_up", "move_down")
    return input_vector.normalized()