class_name EnergyOrb
extends Area3D

@export var rotation_speed: float = 2.0

func _ready() -> void:
	body_entered.connect(_on_body_entered)

func _process(delta: float) -> void:
	rotate_y(rotation_speed * delta)

func _on_body_entered(body: Node) -> void:
	if body is Player:
		body.collected_orb.emit()
		queue_free()