extends Node3D
## Collectible orb that gives points.

signal orb_collected

@export var rotation_speed: float = 3.0
@export var bob_amplitude: float = 0.5
@export var bob_frequency: float = 2.0

@onready var area: Area3D = $Area3D

var _time: float = 0.0

func _ready() -> void:
	area.body_entered.connect(_on_body_entered)

func _process(delta: float) -> void:
	_time += delta
	rotate(Vector3.UP, rotation_speed * delta)
	position.y = sin(_time * bob_frequency) * bob_amplitude

func _on_body_entered(body: Node3D) -> void:
	if body.is_in_group("player"):
		orb_collected.emit()
		queue_free()