extends RefCounted

class_name InputHandler

const Constants := preload("res://scripts/player_controller/constants.gd")

var jump_pressed := false
var jump_just_pressed := false
var move_direction := 0.0
var coyote_timer := 0.0
var jump_buffer_timer := 0.0

func _process(delta: float) -> void:
	jump_just_pressed = false
	_poll_input()
	_update_timers(delta)

func _poll_input() -> void:
	move_direction = 0.0
	if Input.is_action_pressed(Constants.MOVE_LEFT):
		move_direction -= 1.0
	if Input.is_action_pressed(Constants.MOVE_RIGHT):
		move_direction += 1.0

	if Input.is_action_just_pressed(Constants.JUMP):
		jump_just_pressed = true
		jump_pressed = true
	elif Input.is_action_pressed(Constants.JUMP):
		jump_pressed = true
	else:
		jump_pressed = false

func _update_timers(delta: float) -> void:
	if not _is_on_floor():
		coyote_timer += delta
	else:
		coyote_timer = 0.0

	if jump_just_pressed:
		jump_buffer_timer = Constants.JUMP_BUFFER_TIME
	else:
		jump_buffer_timer -= delta
		jump_buffer_timer = max(jump_buffer_timer, 0.0)

func _is_on_floor() -> bool:
	return false

func get_move_direction() -> float:
	return move_direction

func can_jump() -> bool:
	return (jump_just_pressed or jump_buffer_timer > 0.0) and (coyote_timer <= Constants.COYOTE_TIME or _is_on_floor())

func reset_jump() -> void:
	jump_just_pressed = false
	jump_buffer_timer = 0.0