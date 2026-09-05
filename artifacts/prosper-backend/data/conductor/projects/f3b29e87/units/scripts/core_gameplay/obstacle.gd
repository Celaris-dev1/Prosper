extends Area3D

## Rotating barrier that scrolls toward the player along +Z.
## Destroys the player on contact.

const PlayerShip = preload("res://scripts/core_gameplay/player.gd")
@export var rotation_speed: Vector3 = Vector3(0.0, 2.0, 0.0)
@export var scroll_speed: float = 10.0


func _ready() -> void:
	body_entered.connect(_on_body_entered)


func _physics_process(delta: float) -> void:
	rotate_x(rotation_speed.x * delta)
	rotate_y(rotation_speed.y * delta)
	rotate_z(rotation_speed.z * delta)
	global_position.z += scroll_speed * delta


func _on_body_entered(body: Node) -> void:
	if body is PlayerShip:
		body.died.emit()