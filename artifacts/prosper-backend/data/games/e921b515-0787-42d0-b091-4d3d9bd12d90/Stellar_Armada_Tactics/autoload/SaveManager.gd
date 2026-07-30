extends Node

const SAVE_FILE_PATH := "user://save_data.json"

func has_save() -> bool:
	return FileAccess.file_exists(SAVE_FILE_PATH)

func save_data(data: Dictionary) -> void:
	var file := FileAccess.open(SAVE_FILE_PATH, FileAccess.WRITE)
	if file == null:
		push_error("Failed to open save file for writing.")
		return
	
	file.store_string(JSON.stringify(data))
	file.close()
	print("Game Saved Successfully.")

func load_data() -> Dictionary:
	if not has_save():
		return {}
	
	var file := FileAccess.open(SAVE_FILE_PATH, FileAccess.READ)
	if file == null:
		push_error("Failed to open save file for reading.")
		return {}
	
	var json_string := file.get_as_text()
	file.close()
	
	var parser := JSON.new()
	var error := parser.parse(json_string)
	if error != OK:
		push_error("Failed to parse save data JSON.")
		return {}
	
	return parser.data as Dictionary