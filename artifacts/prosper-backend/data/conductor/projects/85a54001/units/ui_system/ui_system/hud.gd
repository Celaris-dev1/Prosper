extends Control

# HUD script for displaying score and energy.

@onready var score_label: Label = $ScoreLabel
@onready var energy_label: Label = $EnergyLabel

func set_score(value: int) -> void:
    score_label.text = "Score: %d" % value

func set_energy(value: int) -> void:
    energy_label.text = "Energy: %d" % value