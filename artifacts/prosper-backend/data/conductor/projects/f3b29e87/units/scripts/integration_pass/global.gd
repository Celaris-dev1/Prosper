extends Node

# Global singleton for shared state across the game.
# Register this as an autoload in project.godot.

signal score_changed(new_score)

var score: int = 0
var lives: int = 3
var current_level: int = 1

func reset_game():
	score = 0
	lives = 3
	current_level = 1

func add_score(points: int):
	score += points
	score_changed.emit(score)