extends Node3D
## Main scene controller.
## Wires the game world and UI together, manages game state transitions.

const GameManager = preload("res://scripts/core_gameplay/game_manager.gd")
signal game_started
signal game_over

@onready var game_world: Node3D = null
@onready var ui_layer: CanvasLayer = null

var _game_scene: PackedScene = preload("res://scenes/game_world.tscn")
var _ui_scene: PackedScene = preload("res://scenes/ui/hud.tscn")

func _ready() -> void:
	# Connect to GameManager signals
	GameManager.game_state_changed.connect(_on_game_state_changed)
	GameManager.score_updated.connect(_on_score_updated)
	GameManager.game_over.connect(_on_game_over)

	# Start in menu state
	GameManager.set_state(GameManager.State.MENU)

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("pause"):
		_toggle_pause()

func _toggle_pause() -> void:
	if GameManager.state == GameManager.State.PLAYING:
		get_tree().paused = true
		GameManager.set_state(GameManager.State.PAUSED)
	elif GameManager.state == GameManager.State.PAUSED:
		get_tree().paused = false
		GameManager.set_state(GameManager.State.PLAYING)

func _on_game_state_changed(new_state: int) -> void:
	match new_state:
		GameManager.State.MENU:
			_show_menu()
		GameManager.State.PLAYING:
			_start_game()
		GameManager.State.GAME_OVER:
			_show_game_over()
		GameManager.State.PAUSED:
			# UI handles pause overlay
			pass

func _show_menu() -> void:
	# Instantiate menu UI if not present
	if ui_layer == null:
		ui_layer = CanvasLayer.new()
		add_child(ui_layer)
	var menu_scene: PackedScene = preload("res://scenes/ui/main_menu.tscn")
	var menu = menu_scene.instantiate()
	ui_layer.add_child(menu)
	menu.start_game.connect(_on_start_game_pressed)

func _start_game() -> void:
	# Remove menu/game over UI
	_clear_ui()
	# Instantiate game world
	if game_world == null:
		game_world = _game_scene.instantiate()
		add_child(game_world)
	# Reset score
	GameManager.reset_score()
	# Show HUD
	var hud = _ui_scene.instantiate()
	ui_layer.add_child(hud)
	game_started.emit()

func _show_game_over() -> void:
	_clear_ui()
	var game_over_scene: PackedScene = preload("res://scenes/ui/game_over.tscn")
	var game_over = game_over_scene.instantiate()
	ui_layer.add_child(game_over)
	game_over.restart_requested.connect(_on_restart_pressed)
	game_over.menu_requested.connect(_on_menu_pressed)

func _clear_ui() -> void:
	if ui_layer:
		for child in ui_layer.get_children():
			child.queue_free()

func _on_start_game_pressed() -> void:
	GameManager.set_state(GameManager.State.PLAYING)

func _on_restart_pressed() -> void:
	GameManager.set_state(GameManager.State.PLAYING)

func _on_menu_pressed() -> void:
	GameManager.set_state(GameManager.State.MENU)

func _on_score_updated(new_score: int) -> void:
	# HUD listens to GameManager directly; no action needed here
	pass

func _on_game_over() -> void:
	GameManager.set_state(GameManager.State.GAME_OVER)