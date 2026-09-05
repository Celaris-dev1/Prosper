extends Area3D

## Collectible energy orb. Scrolls toward the player along +Z and
## bobs gently up and down. Emits `collected` when the player touches it.

const PlayerShip = preload("res://scripts/core_gameplay/player.gd")
signal collected

@export var scroll_speed: float = 10.0
@export var bob_amplitude: float = 0.4
@export var bob_frequency: float = 2.0

var _base_y: float = 0.0


func _ready() -> void:
	body_entered.connect(_on_body_entered)
	_base_y = global_position.y


func _physics_process(delta: float) -> void:
	global_position.z += scroll_speed * delta
	global_position.y = _base_y + sin(Time.get_ticks_msec() / 1000.0 * bob_frequency) * bob_amplitude


func _on_body_entered(body: Node) -> void:
	if body is PlayerShip:
		collected.emit()
		queue_free()