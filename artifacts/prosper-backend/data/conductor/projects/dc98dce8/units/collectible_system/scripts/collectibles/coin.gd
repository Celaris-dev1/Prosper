extends Area2D

## Coin collectible with collision, animation, and double-collection prevention

@export var value: int = 100
@export var respawn_time: float = 5.0

@onready var animation_player: AnimationPlayer = $AnimationPlayer
@onready var sprite: Sprite2D = $Sprite2D
@onready var collision_shape: CollisionShape2D = $CollisionShape2D

var collected: bool = false
var original_position: Vector2

func _ready():
	original_position = global_position
	# Connect body_entered signal
	body_entered.connect(_on_body_entered)

func _on_body_entered(body: Node2D) -> void:
	if collected:
		return
	if body.is_in_group("player"):
		_collect()

func _collect() -> void:
	collected = true
	# Disable collision immediately to prevent double-collection
	collision_shape.set_deferred("disabled", true)
	sprite.visible = false

	# Play collection animation/particles
	animation_player.play("collect")
	# Notify score manager
	var score_manager: ScoreManager = get_node("/root/ScoreManager")
	if score_manager:
		score_manager.add_score(value)
		score_manager.spawn_collect_effect(global_position)

	# Respawn after delay (handled by level_system if needed)
	# For now, just queue free (level will respawn if needed)
	queue_free()

func reset() -> void:
	collected = false
	collision_shape.disabled = false
	sprite.visible = true
	global_position = original_position