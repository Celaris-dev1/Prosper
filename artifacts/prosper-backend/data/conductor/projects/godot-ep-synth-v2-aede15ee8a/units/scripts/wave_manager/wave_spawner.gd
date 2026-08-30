extends Node
class_name WaveSpawner

const WaveConfig = preload("res://scripts/wave_manager/wave_config.gd")
const WaveTimer = preload("res://scripts/wave_manager/wave_timer.gd")
signal enemy_spawned(enemy: Node2D)
signal spawn_error(error: String)

@onready var _timer: WaveTimer = WaveTimer.new()

var _config: WaveConfig
var _current_wave: int = 0
var _enemies_spawned: int = 0
var _target_enemies: int = 0

func _ready() -> void:
	add_child(_timer)
	_timer.wave_delay_finished.connect(_on_wave_delay_finished)
	_timer.spawn_interval_finished.connect(_on_spawn_interval_finished)

func initialize(config: WaveConfig) -> void:
	_config = config
	_current_wave = 0

func start_wave(wave_number: int) -> void:
	_current_wave = wave_number
	_target_enemies = int(_config.base_enemy_count * pow(_config.difficulty_scaling, wave_number - 1))
	_enemies_spawned = 0
	_timer.start_wave_delay(_config.wave_delay)

func _on_wave_delay_finished() -> void:
	_spawn_next_enemy()

func _on_spawn_interval_finished() -> void:
	_spawn_next_enemy()

func _spawn_next_enemy() -> void:
	if _enemies_spawned >= _target_enemies:
		return

	if _config.enemy_scenes.is_empty():
		emit_signal("spawn_error", "No enemy scenes configured")
		return

	var enemy_scene = _config.enemy_scenes[randi() % _config.enemy_scenes.size()]
	var enemy = enemy_scene.instantiate()
	if enemy == null:
		emit_signal("spawn_error", "Failed to instantiate enemy scene")
		return

	get_parent().add_child(enemy)
	enemy.position = Vector2(randi_range(-100, 100), randi_range(-100, 100))
	emit_signal("enemy_spawned", enemy)
	_enemies_spawned += 1

	if _enemies_spawned < _target_enemies:
		_timer.start_spawn_interval(_config.spawn_interval)