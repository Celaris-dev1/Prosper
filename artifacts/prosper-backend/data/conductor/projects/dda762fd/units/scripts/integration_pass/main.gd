extends Node3D

# Integration script for the game.
# Wires together core gameplay and UI systems.

# Preload references to other units' scripts.
const GameManagerScript = preload("res://scripts/core_gameplay/game_manager.gd")
const UIManagerScript = preload("res://scripts/ui_system/ui_manager.gd")

# References to the instantiated nodes.
var game_manager: Node
var ui_manager: Node

func _ready() -> void:
	# Instantiate the game manager and UI manager as children.
	game_manager = GameManagerScript.new()
	add_child(game_manager)
	
	ui_manager = UIManagerScript.new()
	add_child(ui_manager)
	
	# Connect signals between systems.
	_connect_signals()
	
	# Initialize the game.
	game_manager.start_game()
	
	# Set up input handling for joystick.
	_setup_joystick()

func _connect_signals() -> void:
	# Connect score updates from game manager to UI.
	game_manager.score_changed.connect(ui_manager.update_score)
	# Connect game over to UI.
	game_manager.game_over.connect(ui_manager.show_game_over)
	# Connect collectible picked up to UI (optional).
	game_manager.orb_collected.connect(ui_manager.show_collect_feedback)

func _setup_joystick() -> void:
	# Check for connected joypads and enable joystick input.
	var joypads = Input.get_connected_joypads()
	if joypads.size() > 0:
		# Enable joystick input for the first connected pad.
		Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE) # Not needed, but keep.
		# The input actions already have joystick bindings.
		pass

func _process(delta: float) -> void:
	# Handle joystick input manually if needed.
	# The input actions already map joystick axes, so this is optional.
	# Example: use Input.get_vector for combined movement.
	var move_vector = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if move_vector != Vector2.ZERO:
		# Pass to game manager if it expects a vector.
		game_manager.set_movement_input(move_vector)
	else:
		# Fallback to keyboard-only if no joystick.
		game_manager.set_movement_input(Vector2(
			Input.get_action_strength("move_right") - Input.get_action_strength("move_left"),
			Input.get_action_strength("move_down") - Input.get_action_strength("move_up")
		))
	
	# Check for collect action.
	if Input.is_action_just_pressed("collect"):
		game_manager.collect_orb()