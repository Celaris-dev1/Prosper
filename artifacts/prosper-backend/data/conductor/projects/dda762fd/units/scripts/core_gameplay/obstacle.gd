extends Node3D
## Obstacle that rotates and damages the player on collision.

signal obstacle_hit

@export var rotation_speed: float = 2.0
@export var move_speed: float = 5.0

@onready var area: Area3D = $Area3D

func _ready() -> void:
	area.body_entered.connect(_on_body_entered)

func _process(delta: float) -> void:
	rotate(Vector3.UP, rotation_speed * delta)
	translate(Vector3.BACK * move_speed * delta)

func _on_body_entered(body: Node3D) -> void:
	if body.is_in_group("player"):
		obstacle_hit.emit()