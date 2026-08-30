class_name CameraFollow
extends Camera3D

@export var target: Node3D
@export var offset: Vector3 = Vector3(0, 2.0, 5.0)
@export var smoothing: float = 5.0

func _physics_process(delta: float) -> void:
    if target:
        var desired = target.global_position + offset
        global_position = global_position.lerp(desired, smoothing * delta)
        look_at(target.global_position + Vector3(0, 1.0, 0))