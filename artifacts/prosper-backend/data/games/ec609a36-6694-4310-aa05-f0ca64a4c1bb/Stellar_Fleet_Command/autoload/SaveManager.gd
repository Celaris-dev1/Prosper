extends Node

const SAVE_PATH := "user://stellar_fleet_save.json"

signal save_success()
signal save_failure(error_msg: String)
signal load_success(data: Dictionary)
signal load_failure(error_msg: String)

var save_data: Dictionary = {}

func _ready() -> void:
	load_progression()

func save_progression(score: int, wave: int, ship_class_name: String) -> void:
	save_data = {
		"last_score": score,
		"max_wave_reached": wave,
		"selected_ship": ship_class_name,
		"timestamp": Time.get_unix_time_from_system()
	}
	
	var file := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify(save_data))
		file.close()
		save_success.emit()
	else:
		save_failure.emit("Could not open file for writing.")

func load_progression() -> void:
	var file := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if file != null:
		var json_str := file.get_as_text()
		file.close()
		
		var parser := JSON.new()
		var parse_result := parser.parse(json_str)
		
		if parse_result == OK:
			save_data = parser.data
			load_success.emit(save_data)
		else:
			load_failure.emit("Invalid JSON data.")
	else:
		# First time user, return empty defaults
		save_data = {"last_score": 0, "max_wave_reached": 1}
		load_success.emit(save_data)

func get_max_wave() -> int:
	return save_data.get("max_wave_reached", 1)