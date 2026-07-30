extends Node

signal round_started(wave: int)
signal score_update(name: String, score: int)
signal game_over(final_score: int)
signal enemy_killed()

func _ready():
	pass