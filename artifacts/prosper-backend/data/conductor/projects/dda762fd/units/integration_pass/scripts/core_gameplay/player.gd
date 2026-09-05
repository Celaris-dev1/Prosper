class_name Player
extends CharacterBody3D
## Player spaceship controlled by input.

@export var move_speed := 10.0

func _physics_process(delta: float) -> void:
	var input := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	velocity = Vector3(input.x, input.y, 0.0) * move_speed
	move_and_slide()