extends Node

# UI Manager - Handles all UI state transitions and input for the game
enum UIState { START, GAME, GAME_OVER }

@export var start_screen: Node
@export var game_over_screen: Node
@export var hud: Node

var current_state: UIState = UIState.START
var input_buffer: Array = []

func _ready():
	_update_ui_visibility()

func _process(_delta):
	_handle_input_buffer()

func _handle_input_buffer():
	if input_buffer.is_empty():
		return
	if current_state == UIState.START:
		_handle_start_input()
	elif current_state == UIState.GAME:
		_handle_game_input()
	elif current_state == UIState.GAME_OVER:
		_handle_game_over_input()
	input_buffer.clear()

func _handle_start_input():
	for input in input_buffer:
		if input == "start_game":
			transition_to(UIState.GAME)
			return

func _handle_game_input():
	for input in input_buffer:
		if input == "pause":
			# Handle pause (future implementation)
			pass
		elif input == "game_over":
			transition_to(UIState.GAME_OVER)
			return

func _handle_game_over_input():
	for input in input_buffer:
		if input == "restart":
			transition_to(UIState.GAME)
			return
		elif input == "main_menu":
			transition_to(UIState.START)
			return

func transition_to(new_state: UIState):
	var old_state = current_state
	current_state = new_state
	_update_ui_visibility()
	emit_signal("ui_state_changed", old_state, new_state)

func _update_ui_visibility():
	start_screen.visible = (current_state == UIState.START)
	game_over_screen.visible = (current_state == UIState.GAME_OVER)
	hud.visible = (current_state == UIState.GAME)

func queue_input(input: String):
	if _is_valid_input(input):
		input_buffer.append(input)

func _is_valid_input(input: String) -> bool:
	match current_state:
		UIState.START:
			return input == "start_game"
		UIState.GAME:
			return input in ["pause", "game_over"]
		UIState.GAME_OVER:
			return input in ["restart", "main_menu"]
		_:
			return false

signal ui_state_changed(old_state: UIState, new_state: UIState)