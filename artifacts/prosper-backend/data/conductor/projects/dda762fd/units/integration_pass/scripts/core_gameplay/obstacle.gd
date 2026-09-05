class_name Obstacle
extends Node3D

@export var rotation_speed: Vector3 = Vector3(0.0, 1.0, 0.0)
@export var move_speed: float = 5.0

func _process(delta: float) -> void:
	rotate(rotation_speed.normalized(), rotation_speed.length() * delta)
	# Optional forward movement along local -Z
	translate(-transform.basis.z * move_speed * delta)