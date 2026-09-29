class_name VictoryScreen
extends Control

@onready var victory_label: Label = %VictoryLabel
@onready var final_score_label: Label = %FinalScoreLabel

var _all_levels_completed: bool = false

func _ready() -> void:
	visible = false
	if victory_label == null or final_score_label == null:
		push_error("Victory screen labels not found")
		return

func set_all_levels_completed(completed: bool) -> void:
	_all_levels_completed = completed

func show_victory(final_score: int, total_time: float) -> void:
	if not _all_levels_completed:
		push_warning("Attempted to show victory without completing all levels")
		return
	if victory_label:
		victory_label.text = "Victory!"
	if final_score_label:
		var minutes := int(total_time) / 60
		var seconds := int(total_time) % 60
		final_score_label.text = "Final Score: %d\nTime: %02d:%02d" % [final_score, minutes, seconds]
	visible = true