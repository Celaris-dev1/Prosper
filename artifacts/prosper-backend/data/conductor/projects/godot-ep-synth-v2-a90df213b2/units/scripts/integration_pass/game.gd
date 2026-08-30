extends Node2D

## Main game controller that integrates all systems

const SceneLoader = preload("res://scripts/integration_pass/loader.gd")
signal game_started
signal game_over
signal wave_complete(wave_number: int)
signal boss_spawned
signal score_updated(new_score: int)

@export var player_scene: PackedScene
@export var enemy_spawner: Node
@export var hud: Node
@export var audio_manager: Node
@export var particle_manager: Node

var _loader: SceneLoader
var _player: Node2D
var _wave_manager: Node
var _scoring_system: Node
var _current_score: int = 0
var _game_active: bool = false

func _ready():
	_loader = SceneLoader.new()
	_loader.scene_loaded.connect(_on_scene_loaded)
	_loader.load_failed.connect(_on_load_failed)

	# Connect existing systems
	_wave_manager = get_node_or_null("WaveManager")
	_scoring_system = get_node_or_null("ScoringSystem")

	if _wave_manager:
		_wave_manager.connect("wave_complete", Callable(self, "_on_wave_complete"))
		_wave_manager.connect("boss_spawned", Callable(self, "_on_boss_spawned"))

	if _scoring_system:
		_scoring_system.connect("score_updated", Callable(self, "_on_score_updated"))

	start_game()

func start_game():
	_game_active = true
	_current_score = 0
	game_started.emit()

	# Load player
	_loader.load_scene_async("res://scenes/player/player.tscn", self)

func _on_scene_loaded(scene: Node):
	if scene.is_in_group("player"):
		_player = scene as Node2D
		_player.connect("health_depleted", Callable(self, "_on_player_defeated"))

func _on_load_failed(error: String):
	printerr("Scene load failed: %s" % error)
	game_over.emit()

func _on_wave_complete(wave_number: int):
	wave_complete.emit(wave_number)

func _on_boss_spawned():
	boss_spawned.emit()

func _on_score_updated(new_score: int):
	_current_score = new_score
	score_updated.emit(new_score)

func _on_player_defeated():
	_game_active = false
	game_over.emit()

func end_game():
	_game_active = false
	game_over.emit()