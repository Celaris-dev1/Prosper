extends StaticBody3D

@export var speed: float = 10.0
@export var rotation_speed: Vector3 = Vector3(0, 2.0, 0)

func _physics_process(delta):
    # Move towards player (positive Z)
    global_position.z += speed * delta
    rotate(rotation_speed * delta)
    # Remove when behind player
    if global_position.z > 50.0:
        queue_free()