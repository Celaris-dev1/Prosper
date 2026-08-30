extends Node

## Handles the actual spawning of enemies during waves.
## Validates enemy scenes exist before spawning.

signal enemy_spawned(enemy: Node2D, enemy_type: int)
signal spawn_failed(enemy_type: int, reason: String)
signal wave_complete(wave_number: int)

@export var config: WaveConfig
@export var enemy_scenes: Array[PackedScene] = []
@export var spawn_points: Array[Node2D] = []

var _current_wave := 0
var _enemies_remaining := 0
var _spawn_timer: Timer
var _active_enemies := []

func _ready():
	_spawn_timer = Timer.new()
	_spawn_timer.timeout.connect(_on_spawn_timeout)
	add_child(_spawn_timer)
	_validate_enemy_scenes()

func _validate_enemy_scenes():
	if enemy_scenes.size() == 0:
		push_error("No enemy scenes configured in WaveSpawner!")
		return

	for i in range(enemy_scenes.size()):
		if enemy_scenes[i] == null:
			push_error("Enemy scene at index %d is null!" % i)

func start_wave(wave_number: int):
	_current_wave = wave_number
	_enemies_remaining = config.get_enemy_count_for_wave(wave_number)
	_active_enemies.clear()

	if _enemies_remaining > 0:
		var interval := config.get_spawn_interval_for_wave(wave_number)
		_spawn_timer.start(interval)

func _on_spawn_timeout():
	if _enemies_remaining <= 0:
		return

	_spawn_enemy()
	_enemies_remaining -= 1

	if _enemies_remaining > 0:
		var interval := config.get_spawn_interval_for_wave(_current_wave)
		_spawn_timer.start(interval)
	else:
		# Wait for all enemies to be defeated
		pass

func _spawn_enemy():
	if spawn_points.size() == 0:
		spawn_failed.emit(-1, "No spawn points configured")
		return

	var spawn_point := spawn_points[randi() % spawn_points.size()]
	var enemy_type := config.get_random_enemy_type()
	var enemy_scene := _get_enemy_scene_for_type(enemy_type)

	if enemy_scene == null:
		spawn_failed.emit(enemy_type, "No scene configured for enemy type")
		return

	var enemy := enemy_scene.instantiate()
	if enemy == null:
		spawn_failed.emit(enemy_type, "Failed to instantiate enemy")
		return

	# Apply difficulty scaling
	var difficulty := config.get_difficulty_multiplier(_current_wave)
	_apply_difficulty_scaling(enemy, difficulty, enemy_type)

	# Position the enemy
	enemy.global_position = spawn_point.global_position
	get_parent().add_child(enemy)
	_active_enemies.append(enemy)

	# Connect to enemy death signal if available
	if enemy.has_signal("died"):
		enemy.died.connect(_on_enemy_died.bind(enemy))

	enemy_spawned.emit(enemy, enemy_type)

func _get_enemy_scene_for_type(enemy_type: int) -> PackedScene:
	# This should be configured in the editor or via code
	# For now, we'll use a simple mapping based on array index
	if enemy_type < enemy_scenes.size():
		return enemy_scenes[enemy_type]
	return null

func _apply_difficulty_scaling(enemy: Node2D, difficulty: float, enemy_type: int):
	# Base scaling for all enemies
	if enemy.has_method("set_health"):
		enemy.set_health(enemy.get_health() * difficulty)
	if enemy.has_method("set_speed"):
		enemy.set_speed(enemy.get_speed() * (1.0 + (difficulty * 0.1)))
	if enemy.has_method("set_damage"):
		enemy.set_damage(enemy.get_damage() * difficulty)

	# Type-specific scaling
	match enemy_type:
		WaveConfig.EnemyType.FAST:
			if enemy.has_method("set_speed"):
				enemy.set_speed(enemy.get_speed() * 1.5)
		WaveConfig.EnemyType.TANK:
			if enemy.has_method("set_health"):
				enemy.set_health(enemy.get_health() * 1.5)
		WaveConfig.EnemyType.RANGED:
			if enemy.has_method("set_attack_range"):
				enemy.set_attack_range(enemy.get_attack_range() * 1.2)

func _on_enemy_died(enemy: Node2D):
	if enemy in _active_enemies:
		_active_enemies.erase(enemy)

	# Check if wave is complete (all enemies spawned and defeated)
	if _enemies_remaining <= 0 and _active_enemies.size() == 0:
		wave_complete.emit(_current_wave)

func terminate_wave():
	# Clean up any remaining enemies
	for enemy in _active_enemies:
		if is_instance_valid(enemy):
			enemy.queue_free()
	_active_enemies.clear()
	_enemies_remaining = 0
	_spawn_timer.stop()