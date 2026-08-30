extends RefCounted

class_name LevelGenerator

const BrickConfig := preload("res://scripts/brick_config.gd")
const LevelData := preload("res://scripts/level_data.gd")

## Generate a level with specified parameters
static func generate_level(level_num: int, min_bricks: int = 10, max_bricks: int = 30) -> LevelData:
	var level: LevelData = LevelData.new()
	level.level_number = level_num

	var brick_count: int = randi_range(min_bricks, max_bricks)
	# Ensure at least one brick
	brick_count = max(brick_count, 1)

	var rows: int = 3 + (level_num % 4)  # 3-6 rows based on level
	var cols: int = min(BrickConfig.MAX_BRICKS_PER_ROW, brick_count)

	# Calculate starting position
	var start_x: float = (BrickConfig.SCREEN_WIDTH - (cols * (BrickConfig.BRICK_SIZE.x + BrickConfig.BRICK_PADDING))) / 2.0
	var start_y: float = 100.0 + (level_num * 50.0)  # Higher levels start lower

	var placed: int = 0
	var y_offset: float = 0.0

	# Generate bricks in a grid pattern with some randomness
	for row in range(rows):
		if placed >= brick_count:
			break
		var x_offset: float = 0.0
		var bricks_in_row: int = min(cols, brick_count - placed)

		for col in range(bricks_in_row):
			if placed >= brick_count:
				break

			var pos: Vector2 = Vector2(start_x + x_offset, start_y + y_offset)
			# Random hit count (1-3)
			var hits: int = randi_range(1, 3)
			# Higher levels have more durable bricks
			if level_num > 1:
				hits = min(hits + (level_num - 1), 3)

			level.add_brick(pos, hits)
			x_offset += BrickConfig.BRICK_SIZE.x + BrickConfig.BRICK_PADDING
			placed += 1

		y_offset += BrickConfig.BRICK_SIZE.y + BrickConfig.BRICK_PADDING

	# Add some random bricks for complexity
	if placed < brick_count:
		for i in range(brick_count - placed):
			var pos: Vector2 = Vector2(
				randf_range(0, BrickConfig.SCREEN_WIDTH - BrickConfig.BRICK_SIZE.x),
				randf_range(100, 400)
			)
			var hits: int = randi_range(1, 3)
			level.add_brick(pos, hits)

	# Validate and regenerate if invalid (shouldn't happen with our algorithm)
	if not level.validate():
		return generate_level(level_num, min_bricks, max_bricks)

	return level

## Save level to JSON file
static func save_level_to_file(level: LevelData, file_path: String) -> void:
	var file: FileAccess = FileAccess.open(file_path, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(level.to_dict()))
		file.close()