extends RefCounted

const Enemy = preload("res://scripts/enemy_system/enemy.gd")
signal target_acquired(target_position: Vector2)

var enemy: Enemy
var target_position: Vector2 = Vector2.ZERO
var movement_pattern: int = 0
var pattern_timer: float = 0.0
var pattern_duration: float = 2.0
var chase_range: float = 300.0
var wander_range: float = 200.0
var wander_timer: float = 0.0
var wander_direction: Vector2 = Vector2.ZERO

enum MovementPattern { CHASE, WANDER, STRAFE, CIRCLE }

func _init(owner: Enemy):
	enemy = owner

func initialize():
	_randomize_movement_pattern()
	_randomize_wander_direction()

func update(delta: float):
	_pattern_update(delta)
	_target_update(delta)

func _pattern_update(delta: float):
	pattern_timer += delta
	if pattern_timer >= pattern_duration:
		_randomize_movement_pattern()
		pattern_timer = 0.0

func _target_update(delta: float):
	if _is_player_in_range():
		target_position = _get_player_position()
		target_acquired.emit(target_position)
		movement_pattern = MovementPattern.CHASE
	else:
		target_position = Vector2.ZERO

func _randomize_movement_pattern():
	movement_pattern = randi() % 4
	pattern_duration = randf_range(1.0, 4.0)

func _randomize_wander_direction():
	wander_direction = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)).normalized()
	wander_timer = randf_range(1.0, 3.0)

func get_direction() -> Vector2:
	match movement_pattern:
		MovementPattern.CHASE:
			return _chase_direction()
		MovementPattern.WANDER:
			return _wander_direction()
		MovementPattern.STRAFE:
			return _strafe_direction()
		MovementPattern.CIRCLE:
			return _circle_direction()
	return Vector2.ZERO

func _chase_direction() -> Vector2:
	if target_position != Vector2.ZERO:
		return (target_position - enemy.global_position).normalized()
	return Vector2.ZERO

func _wander_direction() -> Vector2:
	wander_timer -= get_physics_process_delta_time()
	if wander_timer <= 0.0:
		_randomize_wander_direction()
	return wander_direction

func _strafe_direction() -> Vector2:
	var perpendicular = Vector2(-wander_direction.y, wander_direction.x)
	return perpendicular

func _circle_direction() -> Vector2:
	var to_target = (target_position - enemy.global_position).normalized()
	var perpendicular = Vector2(-to_target.y, to_target.x)
	return (to_target + perpendicular).normalized()

func _is_player_in_range() -> bool:
	var player = _get_player()
	if not player:
		return false
	var distance = enemy.global_position.distance_to(player.global_position)
	return distance <= chase_range

func _get_player_position() -> Vector2:
	var player = _get_player()
	return player.global_position if player else Vector2.ZERO

func _get_player() -> Node2D:
	var player_node = get_tree().get_first_node_in_group("player")
	return player_node if player_node else null