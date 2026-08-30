extends RefCounted

## Level data structure and serialization for Block Blaster.
## Uses brick_config.gd for constants.

class_name LevelData

# Brick data structure
class BrickData:
	var grid_x: int
	var grid_y: int
	var hit_count: int
	var color: Color

	func _init(p_grid_x: int, p_grid_y: int, p_hit_count: int):
		grid_x = p_grid_x
		grid_y = p_grid_y
		hit_count = p_hit_count
		color = BrickConfig.get_color_from_hits(p_hit_count)

# Level data structure
var level_number: int
var bricks: Array[BrickData] = []
var total_bricks: int = 0

# Initialize empty level
func _init(p_level_number: int):
	level_number = p_level_number

# Add a brick to the level
func add_brick(p_grid_x: int, p_grid_y: int, p_hit_count: int) -> void:
	var brick: BrickData = BrickData.new(p_grid_x, p_grid_y, p_hit_count)
	bricks.append(brick)
	total_bricks += 1

# Validate all brick positions
func validate_bricks() -> bool:
	for brick in bricks:
		var pos: Vector2 = BrickConfig.grid_to_position(brick.grid_x, brick.grid_y)
		if not BrickConfig.is_position_valid(pos.x, pos.y):
			return false
	# Check for overlaps
	for i in range(bricks.size()):
		for j in range(i + 1, bricks.size()):
			if bricks[i].grid_x == bricks[j].grid_x and bricks[i].grid_y == bricks[j].grid_y:
				return false
	return true

# Convert to dictionary for JSON serialization
func to_dict() -> Dictionary:
	var result: Dictionary = {
		"level_number": level_number,
		"total_bricks": total_bricks,
		"bricks": []
	}
	for brick in bricks:
		result["bricks"].append({
			"grid_x": brick.grid_x,
			"grid_y": brick.grid_y,
			"hit_count": brick.hit_count,
			"color": {
				"r": brick.color.r,
				"g": brick.color.g,
				"b": brick.color.b,
				"a": brick.color.a
			}
		})
	return result

# Create from dictionary (JSON deserialization)
func from_dict(data: Dictionary) -> LevelData:
	var level: LevelData = LevelData.new(data.get("level_number", 1))
	for brick_data in data.get("bricks", []):
		var color: Color = Color(
			brick_data["color"]["r"],
			brick_data["color"]["g"],
			brick_data["color"]["b"],
			brick_data["color"]["a"]
		)
		var brick: BrickData = BrickData.new(
			brick_data["grid_x"],
			brick_data["grid_y"],
			brick_data["hit_count"]
		)
		brick.color = color
		level.bricks.append(brick)
	level.total_bricks = data.get("total_bricks", level.bricks.size())
	return level