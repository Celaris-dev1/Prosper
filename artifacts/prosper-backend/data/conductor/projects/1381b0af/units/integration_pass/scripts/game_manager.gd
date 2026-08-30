class_name GameManager
extends Node

signal score_changed(new_score)
signal lives_changed(new_lives)
signal game_over
signal game_won

var score = 0
var lives = 3
var game_active = false

func start_game():
	score = 0
	lives = 3
	game_active = true
	score_changed.emit(score)
	lives_changed.emit(lives)

func add_score(points):
	score += points
	score_changed.emit(score)

func lose_life():
	lives -= 1
	lives_changed.emit(lives)
	if lives <= 0:
		game_active = false
		game_over.emit()

func win_game():
	game_active = false
	game_won.emit()