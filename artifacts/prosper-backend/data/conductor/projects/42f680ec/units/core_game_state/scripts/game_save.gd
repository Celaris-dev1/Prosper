extends RefCounted
class_name GameSave

const Constants := preload("res://scripts/game_constants.gd")

signal save_completed(success: bool, message: String)
signal load_completed(success: bool, message: String)

var _file: FileAccess

func save_game(state: Dictionary) -> void:
	var save_data: Dictionary = {
		"version": Constants.SAVE_VERSION,
		"data": state,
		"checksum": _calculate_checksum(state)
	}
	_file = FileAccess.open(Constants.SAVE_SLOT, FileAccess.WRITE)
	if _file == null:
		save_completed.emit(false, "Failed to open save file")
		return

	_file.store_buffer(_dict_to_bytes(save_data))
	_file.close()
	save_completed.emit(true, "Game saved successfully")

func load_game() -> Dictionary:
	if not FileAccess.file_exists(Constants.SAVE_SLOT):
		load_completed.emit(false, "No save file found")
		return {}

	_file = FileAccess.open(Constants.SAVE_SLOT, FileAccess.READ)
	if _file == null:
		load_completed.emit(false, "Failed to open save file")
		return {}

	var raw_data: PackedByteArray = _file.get_buffer(_file.get_length())
	_file.close()

	var save_data: Dictionary = _bytes_to_dict(raw_data)
	if save_data.is_empty():
		load_completed.emit(false, "Corrupted save data")
		return {}

	if not _validate_save(save_data):
		load_completed.emit(false, "Invalid save data checksum")
		return {}

	if save_data.get("version", 0) != Constants.SAVE_VERSION:
		load_completed.emit(false, "Incompatible save version")
		return {}

	load_completed.emit(true, "Game loaded successfully")
	return save_data.get("data", {})

func _validate_save(save_data: Dictionary) -> bool:
	var stored_checksum: String = save_data.get("checksum", "")
	var calculated_checksum: String = _calculate_checksum(save_data.get("data", {}))
	return stored_checksum == calculated_checksum

func _calculate_checksum(data: Dictionary) -> String:
	var json_str: String = JSON.stringify(data)
	var hash: PoolByteArray = Crypto.new().hash(Crypto.HASH_SHA256, json_str.to_utf8_buffer())
	return hash.to_hex_buffer().get_string_from_utf8()

func _dict_to_bytes(dict: Dictionary) -> PackedByteArray:
	return JSON.stringify(dict).to_utf8_buffer()

func _bytes_to_dict(bytes: PackedByteArray) -> Dictionary:
	var parser := JSON.new()
	parser.parse(bytes)
	return parser.get_data()