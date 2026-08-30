extends CharacterBody3D

# Movement parameters
@export var move_speed: float = 5.0
@export var acceleration: float = 10.0
@export var jump_velocity: float = 4.5
@export var gravity: float = 9.8

# References
@onready var animation_fsm: AnimationFSM = $AnimationFSM
@onready var camera: Camera3D = $Camera3D

func _physics_process(delta: float) -> void:
    # Add gravity
    if not is_on_floor():
        velocity.y -= gravity * delta

    # Handle jump
    if Input.is_action_just_pressed("jump") and is_on_floor():
        velocity.y = jump_velocity

    # Get input direction
    var input_dir := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
    var direction := (transform.basis * Vector3(input_dir.x, 0, input_dir.y)).normalized()
    if direction:
        velocity.x = move_toward(velocity.x, direction.x * move_speed, acceleration * delta)
        velocity.z = move_toward(velocity.z, direction.z * move_speed, acceleration * delta)
    else:
        velocity.x = move_toward(velocity.x, 0, acceleration * delta)
        velocity.z = move_toward(velocity.z, 0, acceleration * delta)

    move_and_slide()
    update_animation()
    update_camera(delta)

func update_animation() -> void:
    if not is_on_floor():
        animation_fsm.set_state("jump")
    elif velocity.length() > 0.1:
        animation_fsm.set_state("run")
    else:
        animation_fsm.set_state("idle")

func update_camera(delta: float) -> void:
    if camera:
        camera.global_position = global_position + Vector3(0, 2.0, 5.0)
        camera.look_at(global_position + Vector3(0, 1.0, 0))