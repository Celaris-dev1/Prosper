class_name Obstacle
extends Area3D

@export var rotation_speed: Vector3 = Vector3(0, 0, 1.0)

func _physics_process(delta: float) -> void:
	rotate(rotation_speed * delta)