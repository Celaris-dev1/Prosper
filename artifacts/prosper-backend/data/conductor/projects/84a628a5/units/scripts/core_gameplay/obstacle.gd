extends Area3D

const Player = preload("res://scripts/core_gameplay/player.gd")
signal hit_player

func _ready() -> void:
	body_entered.connect(_on_body_entered)

func _on_body_entered(body: Node3D) -> void:
	if body is Player:
		hit_player.emit()
		# Optionally disable further collisions
		set_deferred("monitoring", false)