extends Node

signal lives_changed(new_lives: int)
signal game_over

@export var initial_lives: int = 3
var _lives: int = initial_lives

@onready var lives_display: Label = $LivesDisplay

func _ready():
	_lives = initial_lives
	lives_display.text = "LIVES: %d" % _lives

func lose_life():
	if _lives > 0:
		_lives -= 1
		lives_display.text = "LIVES: %d" % _lives
		lives_changed.emit(_lives)
		if _lives <= 0:
			game_over.emit()
	return _lives

func add_life():
	_lives += 1
	lives_display.text = "LIVES: %d" % _lives
	lives_changed.emit(_lives)
	return _lives

func reset_lives():
	_lives = initial_lives
	lives_display.text = "LIVES: %d" % _lives
	lives_changed.emit(_lives)