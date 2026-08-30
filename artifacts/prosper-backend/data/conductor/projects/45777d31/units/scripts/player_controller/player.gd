extends CharacterBody2D

const PlayerStateMachine = preload("res://scripts/player_controller/state_machine.gd")
signal died

var state_machine: PlayerStateMachine
var spawn_point: Vector2

@onready var spike_detector: Area2D = $SpikeDetector

func _ready() -> void:
	state_machine = PlayerStateMachine.new(self)
	spawn_point = global_position
	if spike_detector:
		spike_detector.body_entered.connect(_on_spike_detector_body_entered)

func _physics_process(delta: float) -> void:
	state_machine.physics_update(delta)

func die() -> void:
	died.emit()
	respawn()

func respawn() -> void:
	global_position = spawn_point
	velocity = Vector2.ZERO
	state_machine.change_state("idle")

func _on_spike_detector_body_entered(body: Node) -> void:
	if body.is_in_group("spikes"):
		die()