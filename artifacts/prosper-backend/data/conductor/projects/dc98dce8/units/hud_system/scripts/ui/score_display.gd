extends Label

# Standalone score display component for modular use
var current_score: int = 0
const MAX_SCORE: int = 9999

func update_score(new_score: int) -> void:
	current_score = clamp(new_score, 0, MAX_SCORE)
	text = "SCORE: %d" % current_score

func reset() -> void:
	current_score = 0
	text = "SCORE: 0"