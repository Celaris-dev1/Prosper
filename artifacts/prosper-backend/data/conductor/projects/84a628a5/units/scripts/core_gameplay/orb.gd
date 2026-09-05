extends Area3D

const Player = preload("res://scripts/core_gameplay/player.gd")
signal collected

func _ready() -> void:
	body_entered.connect(_on_body_entered)

func _on_body_entered(body: Node3D) -> void:
	if body is Player:
		collected.emit()
		queue_free()