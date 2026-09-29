class_name HUDController
extends CanvasLayer

const UIConstants = preload("res://scripts/ui_system/ui_constants.gd")
@onready var hearts_label: Label = %HeartsLabel
@onready var score_label: Label = %ScoreLabel
@onready var timer_label: Label = %TimerLabel

var _player_health: int = 0
var _score: int = 0
var _level_time: float = 0.0
var _is_player_dead: bool = false

func _ready() -> void:
	if hearts_label == null or score_label == null or timer_label == null:
		push_error("HUD labels not found")
		return
	_update_hearts()
	_update_score()
	_update_timer()

func update_health(value: int) -> void:
	if _is_player_dead:
		return
	_player_health = clampi(value, 0, UIConstants.MAX_HEARTS)
	_update_hearts()

func update_score(value: int) -> void:
	if _is_player_dead:
		return
	_score = clampi(value, 0, UIConstants.MAX_SCORE)
	_update_score()

func update_timer(time_left: float) -> void:
	if _is_player_dead:
		return
	_level_time = maxf(time_left, 0.0)
	_update_timer()

func set_player_dead(dead: bool) -> void:
	_is_player_dead = dead

func _update_hearts() -> void:
	if hearts_label:
		hearts_label.text = "♥".repeat(_player_health) + "♡".repeat(UIConstants.MAX_HEARTS - _player_health)

func _update_score() -> void:
	if score_label:
		score_label.text = str(_score)

func _update_timer() -> void:
	if timer_label:
		var minutes := int(_level_time) / 60
		var seconds := int(_level_time) % 60
		timer_label.text = "%02d:%02d" % [minutes, seconds]