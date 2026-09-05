class_name Obstacle
extends Area3D

@export var rotation_speed: Vector3 = Vector3(0, 1, 0)
@export var movement_speed: Vector3 = Vector3.ZERO

func _ready() -> void:
	body_entered.connect(_on_body_entered)

func _process(delta: float) -> void:
	rotate(rotation_speed * delta)
	if movement_speed != Vector3.ZERO:
		global_position += movement_speed * delta

func _on_body_entered(body: Node) -> void:
	if body is Player:
		body.hit_obstacle.emit()