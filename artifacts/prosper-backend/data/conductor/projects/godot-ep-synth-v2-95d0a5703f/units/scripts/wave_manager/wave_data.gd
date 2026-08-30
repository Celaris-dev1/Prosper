extends RefCounted
class_name WaveData

# Single wave configuration
@export var enemy_types: Array[String] = []
@export var enemy_counts: Array[int] = []
@export var spawn_delay: float = 3.0
@export var simultaneous_spawns: int = 1
@export var formation_pattern: String = "random"

# Validation
func is_valid() -> bool:
	var constants = preload("res://scripts/wave_manager/wave_constants.gd").new()
	# Check arrays match
	if enemy_types.size() != enemy_counts.size():
		return false
	# Check no zero/negative counts
	for count in enemy_counts:
		if count <= 0:
			return false
	# Check delay bounds
	if spawn_delay < constants.MIN_WAVE_DELAY or spawn_delay > constants.MAX_WAVE_DELAY:
		return false
	# Check total enemies within bounds
	var total = 0
	for count in enemy_counts:
		total += count
	if total < constants.MIN_ENEMIES_PER_WAVE or total > constants.MAX_ENEMIES_PER_WAVE:
		return false
	return true

func get_total_enemies() -> int:
	var total = 0
	for count in enemy_counts:
		total += count
	return total