extends Node
class_name SaveManager

const SAVE_PATH := "user://celaris_save.dat"
const HIGH_SCORE_KEY := "high_score"

var high_score: int = 0

func _ready() -> void:
	load_high_score()

func load_high_score() -> void:
	if FileAccess.file_exists(SAVE_PATH):
		var file = FileAccess.open(SAVE_PATH, FileAccess.READ)
		if file != null:
			var data = file.get_var()
			if data.has(HIGH_SCORE_KEY):
				high_score = data[HIGH_SCORE_KEY]
			file.close()
		else:
			push_error("Failed to open save file")
	else:
		high_score = 0

func save_high_score(score: int) -> void:
	if score > high_score:
		high_score = score
		var file = FileAccess.open(SAVE_PATH, FileAccess.WRITE)
		if file != null:
			var data = {HIGH_SCORE_KEY: high_score}
			file.store_var(data)
			file.close()
			print("High Score Saved: ", high_score)
		else:
			push_error("Failed to save file")

func reset_save() -> void:
	if FileAccess.file_exists(SAVE_PATH):
		FileAccess.remove(SAVE_PATH)
		high_score = 0