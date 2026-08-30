extends CharacterBody2D

@export var speed: float = 400.0
@export var min_x: float = 0.0
@export var max_x: float = 1152.0

func _physics_process(delta: float) -> void:
	var direction := Input.get_axis("ui_left", "ui_right")
	velocity.x = direction * speed
	move_and_slide()
	# Clamp position to screen bounds
	position.x = clampf(position.x, min_x, max_x)