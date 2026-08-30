extends CanvasLayer

# ScoreManager.gd - Central score/lives/level state and signal hub
signal score_changed(new_score: int)
signal lives_changed(new_lives: int)
signal level_changed(new_level: int)

const MAX_SCORE: int = 99999999
const MAX_LIVES: int = 3
const MIN_LIVES: int = 0

@export var initial_lives: int = MAX_LIVES:
	set(value):
		if value < MIN_LIVES:
			initial_lives = MIN_LIVES
		elif value > MAX_LIVES:
			initial_lives = MAX_LIVES
		else:
			initial_lives = value

@export var initial_score: int = 0:
	set(value):
		initial_score = max(value, 0)

@export var initial_level: int = 1:
	set(value):
		initial_level = max(value, 1)

var _score: int = 0
var _lives: int = 0
var _level: int = 1

@onready var score_display: ScoreDisplay = $ScoreLabel
@onready var lives_manager: LivesManager = $LivesLabel

func _ready() -> void:
	_score = initial_score
	_lives = initial_lives
	_level = initial_level
	score_display.update_display(_score)
	lives_manager.update_display(_lives)
	$LevelLabel.text = "Level: %d" % _level

func add_score(points: int) -> bool:
	if points <= 0:
		return false
	var new_score: int = _score + points
	if new_score > MAX_SCORE:
		new_score = MAX_SCORE
	if new_score == _score:
		return false
	_score = new_score
	score_changed.emit(_score)
	score_display.update_display(_score)
	return true

func deduct_life() -> bool:
	if _lives <= MIN_LIVES:
		return false
	_lives -= 1
	lives_changed.emit(_lives)
	lives_manager.update_display(_lives)
	return true

func add_life() -> bool:
	if _lives >= MAX_LIVES:
		return false
	_lives += 1
	lives_changed.emit(_lives)
	lives_manager.update_display(_lives)
	return true

func set_lives(value: int) -> bool:
	value = clampi(value, MIN_LIVES, MAX_LIVES)
	if value == _lives:
		return false
	_lives = value
	lives_changed.emit(_lives)
	lives_manager.update_display(_lives)
	return true

func advance_level() -> bool:
	_level += 1
	level_changed.emit(_level)
	$LevelLabel.text = "Level: %d" % _level
	return true

func reset() -> void:
	_score = initial_score
	_lives = initial_lives
	_level = initial_level
	score_changed.emit(_score)
	lives_changed.emit(_lives)
	level_changed.emit(_level)
	score_display.update_display(_score)
	lives_manager.update_display(_lives)
	$LevelLabel.text = "Level: %d" % _level

func get_score() -> int:
	return _score

func get_lives() -> int:
	return _lives

func get_level() -> int:
	return _level

func is_game_over() -> bool:
	return _lives <= MIN_LIVES