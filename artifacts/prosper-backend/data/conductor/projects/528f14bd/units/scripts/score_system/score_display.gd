extends Label

@export var score_manager: ScoreManager

func _ready():
	if score_manager:
		score_manager.connect("score_changed", Callable(self, "_on_score_changed"))
	_on_score_changed(score_manager.score)

func _on_score_changed(new_score: int):
	text = "SCORE: %d" % new_score