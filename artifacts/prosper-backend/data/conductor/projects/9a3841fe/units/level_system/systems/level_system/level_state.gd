extends Node

## LevelState: Manages saving and loading of level state (e.g., collected gear, progress).
## Uses Godot's FileAccess for persistent storage.

signal state_loaded(state: Dictionary)
signal state_saved(success: bool)
signal state_failed(reason: String)

const STATE_FILE := "user://level_state.json"

func save_state(level_id: String, collected_gear: Array, progress: float) -> void:
	var state: Dictionary = {
		"level_id": level_id,
		"collected_gear": collected_gear,
		"progress": progress,
		"timestamp": Time.get_unix_time_from_system()
	}

	var file := FileAccess.open(STATE_FILE, FileAccess.WRITE)
	if file == null:
		state_failed.emit("Failed to open state file for writing")
		return

	file.store_string(JSON.stringify(state))
	file.close()

	state_saved.emit(true)

func load_state(level_id: String) -> Dictionary:
	if not FileAccess.file_exists(STATE_FILE):
		state_failed.emit("No saved state found")
		return {}

	var file := FileAccess.open(STATE_FILE, FileAccess.READ)
	if file == null:
		state_failed.emit("Failed to open state file for reading")
		return {}

	var json := JSON.new()
	var parse_result := json.parse(file.get_as_text())
	file.close()

	if parse_result != OK:
		state_failed.emit("Failed to parse state file")
		return {}

	var state: Dictionary = json.get_data()
	if state.get("level_id", "") != level_id:
		state_failed.emit("State file does not match level_id")
		return {}

	state_loaded.emit(state)
	return state

func clear_state() -> void:
	if FileAccess.file_exists(STATE_FILE):
		var file := FileAccess.open(STATE_FILE, FileAccess.WRITE)
		if file != null:
			file.store_string("")
			file.close()