extends Node
## Manages game state, scoring, and win/lose conditions.

signal score_changed(new_score: int)
signal game_over

@export var start_score: int = 0
@export var score_per_orb: int = 10
@export var max_score: int = 1000

var score: int = 0
var is_game_over: bool = false

func _ready() -> void:
	score = start_score
	score_changed.emit(score)

func add_score(amount: int) -> void:
	if is_game_over:
		return
	score += amount
	score_changed.emit(score)
	if score >= max_score:
		end_game(true)

func on_obstacle_hit() -> void:
	if is_game_over:
		return
	end_game(false)

func end_game(won: bool) -> void:
	is_game_over = true
	game_over.emit()