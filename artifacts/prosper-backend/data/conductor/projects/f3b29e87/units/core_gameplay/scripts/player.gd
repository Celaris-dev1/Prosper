class_name PlayerShip
extends CharacterBody3D

## Player-controlled spaceship. Moves in the X/Y plane while the world
## scrolls toward it along Z. Emits `died` when it collides with an obstacle.
##
## Required input actions (defined in project settings):
##   move_left, move_right, move_up, move_down

signal died

@export var move_speed: float = 12.0
@export var move_bounds: Vector2 = Vector2(8.0, 5.0)
@export var joystick_deadzone: float = 0.15


func _physics_process(delta: float) -> void:
	var input_dir := _read_input()
	velocity = Vector3(input_dir.x, input_dir.y, 0.0) * move_speed
	move_and_slide()
	global_position.x = clampf(global_position.x, -move_bounds.x, move_bounds.x)
	global_position.y = clampf(global_position.y, -move_bounds.y, move_bounds.y)


## Combines keyboard input with the left stick of every connected,
## known gamepad. The result is normalized so diagonal movement is
## not faster than cardinal movement.
func _read_input() -> Vector2:
	var dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	for device in Input.get_connected_joypads():
		if not Input.is_joy_known(device):
			continue
		var stick := Vector2(
			Input.get_joy_axis(device, JOY_AXIS_LEFT_X),
			Input.get_joy_axis(device, JOY_AXIS_LEFT_Y)
		)
		if stick.length() > joystick_deadzone:
			dir += stick
	if dir.length() > 1.0:
		dir = dir.normalized()
	return dir