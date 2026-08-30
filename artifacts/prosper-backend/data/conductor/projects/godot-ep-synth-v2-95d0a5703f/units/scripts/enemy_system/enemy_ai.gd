extends RefCounted

# AI controller for enemies with chase/avoid patterns

const Enemy = preload("res://scripts/enemy_system/enemy.gd")
const EnemyConstants = preload("res://scripts/enemy_system/enemy_constants.gd")
var enemy: Enemy
var player_ref: Node2D
var state: String = "chase"
var flee_health_threshold := EnemyConstants.FLEE_HEALTH_THRESHOLD

func _init(enemy_ref: Enemy) -> void:
	enemy = enemy_ref

func setup() -> void:
	pass

func set_player_reference(player: Node2D) -> void:
	player_ref = player

func update(delta: float) -> void:
	if player_ref == null:
		_idle()
		return

	match state:
		"chase":
			_chase()
		"avoid":
			_avoid()
		"flee":
			_flee()
		_:
			_idle()

	# State transition based on health
	if enemy.get_health_percentage() <= flee_health_threshold:
		state = "flee"

func get_velocity() -> Vector2:
	var direction := Vector2.ZERO
	if player_ref != null:
		direction = (player_ref.position - enemy.position).normalized()
	return direction

func _chase() -> void:
	# Basic chase behavior
	pass

func _avoid() -> void:
	# Avoid obstacles/other enemies
	pass

func _flee() -> void:
	# Flee from player when health is low
	pass

func _idle() -> void:
	# Default behavior when no player reference
	pass