class_name HUD
extends Control

@onready var score_label: Label = $ScoreLabel

func _ready() -> void:
    if not score_label:
        push_error("ScoreLabel not found")

func update_score(score: int) -> void:
    if score_label:
        score_label.text = "Score: %d" % score

func reset_score() -> void:
    update_score(0)