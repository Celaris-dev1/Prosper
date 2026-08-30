extends Label

# Score Display - Handles rendering and updating of the player's score
var current_score: int = 0

func _ready() -> void:
	# Initialize with default score
	update_score(current_score)
	# Error handling for missing font
	if not theme_override_fonts.font:
		theme_override_fonts.font = get_font("font") # Fallback to default
		if not theme_override_fonts.font:
			push_error("No font found for score display - using system default")

func update_score(new_score: int) -> void:
	current_score = new_score
	text = "SCORE: %d" % new_score