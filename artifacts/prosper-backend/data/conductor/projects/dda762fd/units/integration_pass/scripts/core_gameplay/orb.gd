class_name Orb
extends Node3D

@export var rotation_speed: Vector3 = Vector3(0.0, 1.0, 0.0)
@export var bob_amplitude: float = 0.5
@export var bob_frequency: float = 2.0

var _time: float = 0.0

func _process(delta: float) -> void:
	_time += delta
	rotate(rotation_speed.normalized(), rotation_speed.length() * delta)
	position.y = sin(_time * bob_frequency) * bob_amplitude