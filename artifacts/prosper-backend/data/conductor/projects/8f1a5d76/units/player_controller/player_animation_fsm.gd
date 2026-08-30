class_name PlayerAnimationFSM
extends Node

## Simple finite state machine for player animation.
## States: "idle", "moving"

enum State { IDLE, MOVING }

var current_state: State = State.IDLE

func update_state(input_vector: Vector2) -> void:
    var new_state: State = State.MOVING if input_vector.length() > 0 else State.IDLE
    if new_state != current_state:
        _transition_to(new_state)

func _transition_to(new_state: State) -> void:
    current_state = new_state
    # Here you would trigger animation changes, e.g., play animation
    match current_state:
        State.IDLE:
            # Play idle animation
            pass
        State.MOVING:
            # Play moving animation
            pass