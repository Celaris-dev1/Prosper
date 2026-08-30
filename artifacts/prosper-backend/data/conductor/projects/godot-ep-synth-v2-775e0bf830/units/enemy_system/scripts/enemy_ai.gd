extends RefCounted
class_name EnemyAI

@onready var enemy: Enemy
@onready var target: Node2D

var path: PoolVector2Array = []
var current_path_index: int = 0
var wander_timer: float = 0.0
var wander_direction: Vector2 = Vector2.ZERO
var cooldown_timer: float = 0.0

func _init(enemy_node: Enemy):
	enemy = enemy_node

func setup():
	match enemy.movement_mode:
		EnemyConstants.MovementMode.DIRECT:
			# Direct movement needs no additional setup
			pass
		EnemyConstants.MovementMode.PATHFINDING:
			# Would integrate with navigation server if available
			pass
		EnemyConstants.MovementMode.WANDER:
			wander_timer = randf_range(1.0, 3.0)
			wander_direction = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)).normalized()

func update(delta: float):
	if !target or target.is_queued_for_deletion():
		target = get_node("/root/Game/Player") if get_node("/root/Game/Player") else null
		if !target:
			return

	cooldown_timer = max(0, cooldown_timer - delta)

	match enemy.movement_mode:
		EnemyConstants.MovementMode.DIRECT:
			direct_movement(delta)
		EnemyConstants.MovementMode.PATHFINDING:
			pathfinding_movement(delta)
		EnemyConstants.MovementMode.WANDER:
			wander_movement(delta)

func direct_movement(delta: float):
	var direction: Vector2 = (target.global_position - enemy.global_position).normalized()
	enemy.velocity = direction * enemy.speed

func pathfinding_movement(delta: float):
	# Fallback to direct movement if pathfinding fails
	if path.is_empty():
		direct_movement(delta)
		return

	var target_pos: Vector2 = path[current_path_index]
	var direction: Vector2 = (target_pos - enemy.global_position).normalized()

	enemy.velocity = direction * enemy.speed

	if enemy.global_position.distance_to(target_pos) < 10.0:
		current_path_index += 1
		if current_path_index >= path.size():
			# Reached end of path, recalculate or fallback
			current_path_index = 0
			path = []
			direct_movement(delta)

func wander_movement(delta: float):
	wander_timer -= delta
	if wander_timer <= 0.0:
		wander_timer = randf_range(1.0, 3.0)
		wander_direction = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)).normalized()

	enemy.velocity = wander_direction * enemy.speed * 0.5  # Wander is slower

	# Occasionally check for player
	if randf() < 0.1:  # 10% chance per update to notice player
		var player_dist: float = enemy.global_position.distance_to(target.global_position)
		if player_dist < EnemyConstants.ENEMY_DETECTION_RADIUS:
			enemy.movement_mode = EnemyConstants.MovementMode.DIRECT