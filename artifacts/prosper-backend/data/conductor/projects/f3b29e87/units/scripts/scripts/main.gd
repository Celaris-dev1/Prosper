extends Node3D
## Main entry point for the game.
## Wires together the gameplay world and UI systems.

# References to child nodes (assigned in scene or via code)
var game_world: Node3D
var ui_layer: CanvasLayer

# Input actions (must be defined in project.godot)
const ACTION_MOVE_LEFT := "move_left"
const ACTION_MOVE_RIGHT := "move_right"
const ACTION_MOVE_UP := "move_up"
const ACTION_MOVE_DOWN := "move_down"
const ACTION_THRUST := "thrust"
const ACTION_PAUSE := "pause"

# Joystick deadzone
const JOY_DEADZONE := 0.2

func _ready() -> void:
	# Load and instantiate the game world (from core_gameplay unit)
	var game_world_scene := preload("res://scenes/game_world.tscn")
	game_world = game_world_scene.instantiate()
	add_child(game_world)

	# Load and instantiate the UI layer (from ui_system unit)
	var ui_scene := preload("res://scenes/ui_layer.tscn")
	ui_layer = ui_scene.instantiate()
	add_child(ui_layer)

	# Connect signals between gameplay and UI
	_connect_signals()

	# Set up input handling
	_setup_input()

func _connect_signals() -> void:
	# Example: game world emits score_changed, UI updates label
	if game_world.has_signal("score_changed") and ui_layer.has_method("update_score"):
		game_world.score_changed.connect(ui_layer.update_score)
	if game_world.has_signal("game_over") and ui_layer.has_method("show_game_over"):
		game_world.game_over.connect(ui_layer.show_game_over)

func _setup_input() -> void:
	# Ensure input actions exist (they should be defined in project.godot)
	# If not, we can define them programmatically (but better to have them in project settings)
	pass

func _unhandled_input(event: InputEvent) -> void:
	# Handle pause action
	if event.is_action_pressed(ACTION_PAUSE):
		get_tree().paused = not get_tree().paused
		# Notify UI to show pause menu
		if ui_layer.has_method("toggle_pause"):
			ui_layer.toggle_pause(get_tree().paused)

# Helper to get movement vector from keyboard and joystick
func get_movement_vector() -> Vector2:
	var vec := Input.get_vector(ACTION_MOVE_LEFT, ACTION_MOVE_RIGHT, ACTION_MOVE_UP, ACTION_MOVE_DOWN)
	# Add joystick input if any connected
	for device_id in Input.get_connected_joypads():
		if Input.is_joy_known(device_id):
			var joy_vec := Vector2(
				Input.get_joy_axis(device_id, JOY_AXIS_LEFT_X),
				Input.get_joy_axis(device_id, JOY_AXIS_LEFT_Y)
			)
			if joy_vec.length() > JOY_DEADZONE:
				vec += joy_vec.limit_length(1.0)
	return vec.limit_length(1.0)

# Called every frame; pass movement to game world
func _process(delta: float) -> void:
	if game_world and not get_tree().paused:
		var move_vec := get_movement_vector()
		game_world.set_movement_input(move_vec)
		game_world.set_thrust_input(Input.is_action_pressed(ACTION_THRUST))