extends Node

class_name PlayerAnimations

@onready var animation_player: AnimationPlayer = $AnimationPlayer
@onready var sprite: Sprite2D = $Sprite2D

func _ready() -> void:
	if is_instance_valid(animation_player):
		animation_player.play("idle")

func play_animation(animation_name: String) -> void:
	if is_instance_valid(animation_player):
		animation_player.play(animation_name)