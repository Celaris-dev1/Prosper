extends RefCounted

class_name PlayerInputHandler

signal move_input(direction: Vector2)
signal rotate_input(angle: float)

func _init() -> void:
	pass

func process_input(delta: float) -> void:
	var move_dir: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if move_dir.length() > 0.0:
		move_dir = move_dir.normalized()
	move_input.emit(move_dir)

	var rotation: float = 0.0
	if Input.is_action_pressed("rotate_left"):
		rotation -= 1.0
	if Input.is_action_pressed("rotate_right"):
		rotation += 1.0
	rotate_input.emit(rotation * delta)