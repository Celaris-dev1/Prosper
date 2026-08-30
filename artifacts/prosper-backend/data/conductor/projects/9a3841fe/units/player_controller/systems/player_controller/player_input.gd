extends RefCounted

class_name PlayerInputHandler

const Constants := preload("res://systems/player_controller/constants.gd")

signal jump_requested
signal grab_requested
signal climb_up_requested
signal climb_down_requested
signal climb_release_requested

var move_direction: Vector2 = Vector2.ZERO
var is_jump_pressed: bool = false
var is_jump_just_pressed: bool = false
var is_grab_pressed: bool = false
var is_grab_just_pressed: bool = false
var is_climb_up_pressed: bool = false
var is_climb_down_pressed: bool = false
var is_climb_release_pressed: bool = false

func _init() -> void:
	pass

func process_input() -> void:
	is_jump_just_pressed = false
	is_grab_just_pressed = false
	is_climb_up_pressed = false
	is_climb_down_pressed = false
	is_climb_release_pressed = false

	if Input.is_action_just_pressed("jump"):
		is_jump_pressed = true
		is_jump_just_pressed = true
		jump_requested.emit()

	if Input.is_action_pressed("jump"):
		is_jump_pressed = true
	else:
		is_jump_pressed = false

	if Input.is_action_just_pressed("grab"):
		is_grab_pressed = true
		is_grab_just_pressed = true
		grab_requested.emit()

	if Input.is_action_pressed("grab"):
		is_grab_pressed = true
	else:
		is_grab_pressed = false

	if Input.is_action_pressed("climb_up"):
		is_climb_up_pressed = true
		climb_up_requested.emit()
	else:
		is_climb_up_pressed = false

	if Input.is_action_pressed("climb_down"):
		is_climb_down_pressed = true
		climb_down_requested.emit()
	else:
		is_climb_down_pressed = false

	if Input.is_action_just_pressed("climb_release"):
		is_climb_release_pressed = true
		climb_release_requested.emit()
	else:
		is_climb_release_pressed = false

	move_direction = Input.get_vector("move_left", "move_right", "move_up", "move_down")

func is_jump_requested() -> bool:
	return is_jump_just_pressed

func is_grab_requested() -> bool:
	return is_grab_just_pressed

func is_climbing_up() -> bool:
	return is_climb_up_pressed

func is_climbing_down() -> bool:
	return is_climb_down_pressed

func is_climb_release() -> bool:
	return is_climb_release_pressed

func get_move_direction() -> Vector2:
	return move_direction