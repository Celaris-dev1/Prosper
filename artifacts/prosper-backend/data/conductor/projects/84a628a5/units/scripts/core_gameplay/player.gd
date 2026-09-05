extends CharacterBody3D

@export var move_speed: float = 10.0
@export var forward_speed: float = 20.0
@export var lane_width: float = 2.0
@export var lane_count: int = 3

var current_lane: int = 1
var target_x: float = 0.0

func _ready() -> void:
	target_x = _lane_to_x(current_lane)

func _physics_process(delta: float) -> void:
	velocity.z = -forward_speed

	if Input.is_action_just_pressed("move_left"):
		_change_lane(-1)
	if Input.is_action_just_pressed("move_right"):
		_change_lane(1)

	# Optional joystick support (continuous axis)
	var joypads = Input.get_connected_joypads()
	for pad in joypads:
		if Input.is_joy_known(pad):
			var axis = Input.get_joy_axis(pad, JOY_AXIS_LEFT_X)
			if abs(axis) > 0.5:
				if axis > 0.5:
					_change_lane(1)
				elif axis < -0.5:
					_change_lane(-1)
				break

	global_position.x = move_toward(global_position.x, target_x, move_speed * delta)
	move_and_slide()

func _change_lane(direction: int) -> void:
	var new_lane = current_lane + direction
	if new_lane >= 0 and new_lane < lane_count:
		current_lane = new_lane
		target_x = _lane_to_x(current_lane)

func _lane_to_x(lane: int) -> float:
	return (lane - (lane_count - 1) / 2.0) * lane_width