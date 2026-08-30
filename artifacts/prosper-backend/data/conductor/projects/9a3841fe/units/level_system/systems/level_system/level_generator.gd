extends Node

## LevelGenerator: Procedurally generates vertical cliff levels with ledges, pitons, and ice hazards.
## Emits signals for level generation events and exposes methods for controlled generation.

signal level_generated(level_data: Dictionary)
signal generation_failed(reason: String)

@export var min_ledges: int = 5
@export var max_ledges: int = 15
@export var min_pitons: int = 3
@export var max_pitons: int = 10
@export var min_ice_hazards: int = 2
@export var max_ice_hazards: int = 6
@export var min_vertical_spacing: float = 2.0
@export var max_vertical_spacing: float = 5.0
@export var horizontal_spread: float = 10.0
@export var level_height: float = 100.0

@onready var obstacle_pool: ObstaclePool = ObstaclePool.new()
@onready var validator: LevelValidator = LevelValidator.new()

func _ready() -> void:
	obstacle_pool.initialize()
	validator.initialize()

## Generate a new level with procedural obstacles.
## Returns Dictionary with ledges, pitons, ice_hazards, and metadata.
func generate_level(seed: int = -1) -> Dictionary:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	if seed != -1:
		rng.seed = seed
	else:
		rng.randomize()

	var level_data: Dictionary = {
		"ledges": [],
		"pitons": [],
		"ice_hazards": [],
		"metadata": {
			"height": level_height,
			"seed": rng.seed if seed == -1 else seed,
			"generated_at": Time.get_unix_time_from_system()
		}
	}

	# Generate ledges
	var ledge_count: int = rng.randi_range(min_ledges, max_ledges)
	level_data["ledges"] = _generate_obstacles(
		rng, ledge_count, "ledge", min_vertical_spacing, max_vertical_spacing
	)

	# Generate pitons
	var piton_count: int = rng.randi_range(min_pitons, max_pitons)
	level_data["pitons"] = _generate_obstacles(
		rng, piton_count, "piton", min_vertical_spacing * 0.7, max_vertical_spacing * 0.7
	)

	# Generate ice hazards
	var ice_count: int = rng.randi_range(min_ice_hazards, max_ice_hazards)
	level_data["ice_hazards"] = _generate_obstacles(
		rng, ice_count, "ice_hazard", min_vertical_spacing * 1.5, max_vertical_spacing * 1.5
	)

	# Validate the generated level
	if not validator.validate_level(level_data):
		generation_failed.emit("Validation failed: unreachable ledges or overlapping obstacles")
		return {}

	level_generated.emit(level_data)
	return level_data

## Generate a set of obstacles (ledges, pitons, or ice) with random positions.
func _generate_obstacles(
	rng: RandomNumberGenerator, count: int, obstacle_type: String, min_spacing: float, max_spacing: float
) -> Array:
	var obstacles: Array = []
	var current_y: float = min_spacing

	for i in range(count):
		var x_pos: float = rng.randf_range(-horizontal_spread / 2, horizontal_spread / 2)
		var y_pos: float = current_y
		var width: float = rng.randf_range(0.8, 2.0) if obstacle_type == "ledge" else 0.5
		var height: float = 0.3 if obstacle_type == "ledge" else 0.5

		obstacles.append({
			"type": obstacle_type,
			"position": Vector2(x_pos, y_pos),
			"size": Vector2(width, height),
			"id": "%s_%d" % [obstacle_type, i]
		})

		current_y += rng.randf_range(min_spacing, max_spacing)

	return obstacles