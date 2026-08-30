extends Node

## UI Controller - Manages all UI scenes and transitions
## Handles start screen, game over screen, and HUD visibility

signal start_game
signal restart_game
signal return_to_start
signal game_over

@export var start_screen_scene: PackedScene
@export var game_over_scene: PackedScene
@export var hud_scene: PackedScene

var current_start_screen: Node = null
var current_game_over_screen: Node = null
var current_hud: Node = null

var is_game_active: bool = false
var is_transitioning: bool = false

func _ready() -> void:
	_show_start_screen()

func _show_start_screen() -> void:
	if is_transitioning:
		return
	is_transitioning = true

	# Clean up any existing UI
	_cleanup_ui()

	# Create new start screen
	current_start_screen = start_screen_scene.instantiate()
	add_child(current_start_screen)

	# Connect signals
	var start_screen = current_start_screen as Node
	if start_screen.has_method("connect_signals"):
		start_screen.call("connect_signals", self)

	is_game_active = false
	is_transitioning = false

func _show_game_over_screen(score: int) -> void:
	if is_transitioning:
		return
	is_transitioning = true

	# Clean up HUD but keep start screen if we want to return to it
	if current_hud:
		current_hud.queue_free()
		current_hud = null

	# Create game over screen
	current_game_over_screen = game_over_scene.instantiate()
	add_child(current_game_over_screen)

	# Set score and connect signals
	var game_over = current_game_over_screen as Node
	if game_over.has_method("set_score"):
		game_over.call("set_score", score)
	if game_over.has_method("connect_signals"):
		game_over.call("connect_signals", self)

	is_game_active = false
	is_transitioning = false
	emit_signal("game_over")

func _show_hud() -> void:
	if is_transitioning or current_hud:
		return
	is_transitioning = true

	# Clean up start screen if present
	if current_start_screen:
		current_start_screen.queue_free()
		current_start_screen = null

	# Create HUD
	current_hud = hud_scene.instantiate()
	add_child(current_hud)

	# Connect signals if needed
	var hud = current_hud as Node
	if hud.has_method("connect_signals"):
		hud.call("connect_signals", self)

	is_game_active = true
	is_transitioning = false

func _cleanup_ui() -> void:
	"Clean up all UI elements"
	if current_start_screen:
		current_start_screen.queue_free()
		current_start_screen = null
	if current_game_over_screen:
		current_game_over_screen.queue_free()
		current_game_over_screen = null
	if current_hud:
		current_hud.queue_free()
		current_hud = null

func _on_start_game() -> void:
	_show_hud()
	emit_signal("start_game")

func _on_restart_game() -> void:
	_cleanup_ui()
	_show_hud()
	emit_signal("restart_game")

func _on_return_to_start() -> void:
	_cleanup_ui()
	_show_start_screen()
	emit_signal("return_to_start")

func _on_game_over(score: int) -> void:
	_show_game_over_screen(score)