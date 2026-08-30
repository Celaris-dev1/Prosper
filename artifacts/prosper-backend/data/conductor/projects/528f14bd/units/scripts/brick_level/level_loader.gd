extends RefCounted

class_name LevelLoader

const Brick = preload("res://scripts/brick_level/brick.gd")
signal level_loaded(level_data)
signal load_error(error_msg)

@onready var brick_scene: PackedScene = preload("res://scripts/brick.tscn")

func load_level(level_path: String) -> Dictionary:
	var file = FileAccess.open(level_path, FileAccess.READ)
	if file == null:
		load_error.emit("Level file not found: " + level_path)
		return {}

	var content = file.get_as_text()
	file.close()

	var json = JSON.new()
	var parse_result = json.parse(content)
	if parse_result != OK:
		load_error.emit("Invalid JSON in level file: " + level_path)
		return {}

	var level_data = json.get_data()
	if not _validate_level_data(level_data):
		load_error.emit("Invalid level data format: " + level_path)
		return {}

	level_loaded.emit(level_data)
	return level_data

func _validate_level_data(level_data: Dictionary) -> bool:
	if not level_data.has("bricks"):
		return false

	for brick in level_data["bricks"]:
		if not brick.has("position") or not brick.has("size") or not brick.has("color"):
			return false
		if brick["position"].size() != 2 or brick["size"].size() != 2:
			return false

	return true

func create_bricks_from_level(level_data: Dictionary, parent: Node2D) -> Array[Brick]:
	var bricks = []
	for brick_def in level_data.get("bricks", []):
		var brick = brick_scene.instantiate()
		brick.position = Vector2(brick_def["position"])
		brick.size = Vector2(brick_def["size"])
		brick.color = _parse_color(brick_def["color"])
		parent.add_child(brick)
		bricks.append(brick)
	return bricks

func _parse_color(color_str: String) -> Color:
	match color_str.to_lower():
		"red": return Color.RED
		"blue": return Color.BLUE
		"green": return Color.GREEN
		"yellow": return Color.YELLOW
		"purple": return Color.PURPLE
		"orange": return Color.ORANGE
		"cyan": return Color.CYAN
		"pink": return Color.PINK
		"brown": return Color.BROWN
		"gray": return Color.GRAY
		_ : return Color.WHITE