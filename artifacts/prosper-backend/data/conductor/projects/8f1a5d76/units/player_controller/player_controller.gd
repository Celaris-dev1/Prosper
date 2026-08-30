class_name PlayerController
extends CharacterBody2D

## Player controller for the space shooter.
## Handles movement, input, and animation state.

@export var speed: float = 300.0
@export var acceleration: float = 1000.0
@export var friction: float = 800.0

@onready var input_handler: PlayerInput = $PlayerInput
@onready var animation_fsm: PlayerAnimationFSM = $PlayerAnimationFSM

func _ready() -> void:
    # Ensure we have the required nodes
    assert(input_handler != null, "PlayerInput node is required")
    assert(animation_fsm != null, "PlayerAnimationFSM node is required")

func _physics_process(delta: float) -> void:
    var input_vector: Vector2 = input_handler.get_movement_vector()
    var target_velocity: Vector2 = input_vector * speed
    # Smooth movement with acceleration and friction
    if input_vector.length() > 0:
        velocity = velocity.move_toward(target_velocity, acceleration * delta)
    else:
        velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
    move_and_slide()
    # Update animation state based on movement
    animation_fsm.update_state(input_vector)