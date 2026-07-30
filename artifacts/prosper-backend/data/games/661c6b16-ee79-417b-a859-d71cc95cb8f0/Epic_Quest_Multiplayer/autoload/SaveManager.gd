extends Node

const SAVE_PATH = "user://game_save.json"

func save_game(stats: Dictionary, quest: Dictionary) -> void:
	var save_data = {
		"stats": stats,
		"quest": quest,
		"timestamp": Time.get_unix_time_from_system()
	}
	var json_string = JSON.stringify(save_data)
	var file = FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if file:
		file.store_string(json_string)
		file.close()
	else:
		push_error("Failed to save game.")

func load_game() -> Dictionary:
	if not DirAccess.dir_exists_absolute("user"):
		return {}
		
	var file = FileAccess.open(SAVE_PATH, FileAccess.READ)
	if file:
		var json_string = file.get_as_text()
		file.close()
		var json = JSON.new()
		var error = json.parse(json_string)
		if error == OK:
			return json.data as Dictionary
	return {}