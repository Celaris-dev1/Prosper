extends Area2D

class_name Coin

signal collected

@export var value: int = 1
@export var sprite_path: String = "res://assets/sprites/coin.png"
@export var collision_shape: Shape2D

func _ready():
    $Sprite2D.texture = load(sprite_path)
    $CollisionShape2D.shape = collision_shape

func _on_body_entered(body):
    if body.is_in_group("player"):
        emit_signal("collected", value)
        queue_free()

func _on_visibility_notifier_2d_screen_exited():
    queue_free()