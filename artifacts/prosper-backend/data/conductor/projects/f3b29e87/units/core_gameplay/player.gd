class_name Player
extends CharacterBody3D

signal score_changed(new_score: int)
signal game_over

@export var move_speed: float = 10.0
@export var forward_speed: float = 20.0

var score: int = 0

@onready var collision_area: Area3D = $CollisionArea

func _ready() -> void:
	collision_area.body_entered.connect(_on_body_entered)

func _physics_process(delta: float) -> void:
	# Get 2D input from keyboard/joystick
	var input_vector := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	var joy_vector := _get_joystick_vector()
	var combined := input_vector + joy_vector
	if combined.length() > 1.0:
		combined = combined.normalized()
	
	# Forward is -Z (tunnel direction)
	velocity = Vector3(combined.x * move_speed, combined.y * move_speed, -forward_speed)
	move_and_slide()

func _get_joystick_vector() -> Vector2:
	var joypads := Input.get_connected_joypads()
	if joypads.is_empty():
		return Vector2.ZERO
	var device_id := joypads[0]
	if not Input.is_joy_known(device_id):
		return Vector2.ZERO
	var left_x := Input.get_joy_axis(device_id, JOY_AXIS_LEFT_X)
	var left_y := Input.get_joy_axis(device_id, JOY_AXIS_LEFT_Y)
	return Vector2(left_x, left_y)

func add_score(amount: int) -> void:
	score += amount
	score_changed.emit(score)

func _on_body_entered(body: Node) -> void:
	if body is Obstacle:
		game_over.emit()
	elif body is EnergyOrb:
		add_score(10)
		body.queue_free()