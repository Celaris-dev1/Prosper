extends Area3D

@export var speed: float = 10.0
@export var rotation_speed: Vector3 = Vector3(0, 3.0, 0)
@export var score_value: int = 10

func _physics_process(delta):
    global_position.z += speed * delta
    rotate(rotation_speed * delta)
    if global_position.z > 50.0:
        queue_free()