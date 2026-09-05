class_name EnergyOrb
extends Area3D

signal collected

func _ready() -> void:
	body_entered.connect(_on_body_entered)

func _on_body_entered(body: Node) -> void:
	if body is Player:
		collected.emit()
		queue_free()