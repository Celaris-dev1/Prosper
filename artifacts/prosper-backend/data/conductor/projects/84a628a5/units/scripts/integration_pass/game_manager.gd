extends Node
## Global game state manager (autoload).
## Holds score, game state, and emits signals for UI and gameplay.

signal game_state_changed(new_state: int)
signal score_updated(new_score: int)
signal game_over

enum State { MENU, PLAYING, PAUSED, GAME_OVER }

var state: int = State.MENU:
	set(value):
		if state != value:
			state = value
			game_state_changed.emit(state)

var score: int = 0:
	set(value):
		score = value
		score_updated.emit(score)

func reset_score() -> void:
	score = 0

func add_score(points: int) -> void:
	score += points

func set_state(new_state: int) -> void:
	state = new_state

func _ready() -> void:
	# Detect connected joypads for input hints (optional)
	var pads = Input.get_connected_joypads()
	if pads.size() > 0:
		print("Connected joypads: ", pads)
		for pad in pads:
			if Input.is_joy_known(pad):
				print("Joypad ", pad, " is known")
			else:
				print("Joypad ", pad, " is unknown")