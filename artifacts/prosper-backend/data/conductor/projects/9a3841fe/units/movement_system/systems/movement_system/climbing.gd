extends Node

## Climbing: Core grab/release logic and state management for ledge interactions.
## Depends on LedgeDetector for input and validates physics steps.

signal grab_success(ledge_position: Vector3)
signal grab_failed(reason: String)
signal release_success
signal release_failed(reason: String)

@onready var ledge_detector: LedgeDetector = $LedgeDetector
@onready var player_controller: Node = get_node("/root/PlayerController")  # Assumes player_controller is in scene tree

@export var grab_cooldown: float = 0.5
@export var max_grab_distance: float = 1.5
@export var climb_speed: float = 2.0

var is_grabbing: bool = false
var current_ledge: Vector3 = Vector3.INF
var can_grab: bool = true
var cooldown_timer: float = 0.0

func _ready() -> void:
	ledge_detector.ledge_detected.connect(_on_ledge_detected)
	ledge_detector.ledge_undetected.connect(_on_ledge_undetected)
	ledge_detector.invalid_grab_angle.connect(_on_invalid_grab_angle)

func _process(delta: float) -> void:
	if not can_grab:
		cooldown_timer += delta
		if cooldown_timer >= grab_cooldown:
			can_grab = true
			cooldown_timer = 0.0

func _on_ledge_detected(position: Vector3, normal: Vector3, distance: float) -> void:
	if distance > max_grab_distance:
		return
	current_ledge = position
	if not is_grabbing and can_grab:
		_attempt_grab(position)

func _on_ledge_undetected() -> void:
	if is_grabbing:
		_attempt_release("Ledge no longer detected")

func _on_invalid_grab_angle(angle: float) -> void:
	grab_failed.emit("Invalid grab angle: %.1f degrees" % angle)

func _attempt_grab(position: Vector3) -> void:
	if is_grabbing:
		grab_failed.emit("Already grabbing a ledge")
		return

	var player_pos: Vector3 = player_controller.global_position
	var distance: float = player_pos.distance_to(position)
	if distance > max_grab_distance:
		grab_failed.emit("Ledge too far")
		return

	is_grabbing = true
	can_grab = false
	current_ledge = position
	grab_success.emit(position)

func _attempt_release(reason: String = "") -> void:
	if not is_grabbing:
		release_failed.emit("Not grabbing any ledge")
		return

	is_grabbing = false
	current_ledge = Vector3.INF
	release_success.emit()

func force_release() -> void:
	if is_grabbing:
		is_grabbing = false
		current_ledge = Vector3.INF
		release_success.emit()

func get_current_ledge() -> Vector3:
	return current_ledge

func is_player_grabbing() -> bool:
	return is_grabbing