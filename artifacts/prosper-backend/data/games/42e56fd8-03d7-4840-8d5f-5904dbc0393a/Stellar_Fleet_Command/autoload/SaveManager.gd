extends Node

const SAVE_PATH := "user://stellar_fleet_save.json"

# Signal emitted when save/load operations complete
signal save_completed(success: bool)
signal load_completed(success: bool, data: Dictionary)

var save_data: Dictionary = {}

func _ready() -> void:
	load_game()

func save_game(data: Dictionary) -> void:
	save_data = data
	var file := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify(save_data))
		file.close()
		save_completed.emit(true)
		print("Game Saved Successfully")
	else:
		save_completed.emit(false)
		push_error("Failed to open save file for writing.")

func load_game() -> void:
	var file := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if file != null:
		var json_string := file.get_as_text()
		file.close()
		
		var parser := JSON.new()
		var error := parser.parse(json_string)
		
		if error == OK:
			save_data = parser.data
			load_completed.emit(true, save_data)
			print("Game Loaded Successfully")
		else:
			push_error("JSON Parse Error: %s" % error)
			load_completed.emit(false, {})
	else:
		# No save file exists, return empty defaults
		load_completed.emit(false, {})
		print("No Save Data Found")

func get_save_data() -> Dictionary:
	return save_data

func clear_save() -> void:
	if FileAccess.file_exists(SAVE_PATH):
		FileAccess.remove(SAVE_PATH)
		save_data = {}
		print("Save Data Cleared")