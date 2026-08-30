extends Node

## LevelValidator: Validates level data integrity (e.g., unreachable ledges, overlapping obstacles).

func initialize() -> void:
	pass

## Validate a level's data structure and playability.
## Returns true if valid, false otherwise.
func validate_level(level_data: Dictionary) -> bool:
	if not _validate_structure(level_data):
		return false
	if not _validate_reachability(level_data):
		return false
	if not _validate_no_overlaps(level_data):
		return false
	return true

## Check if the level data has the required structure.
func _validate_structure(level_data: Dictionary) -> bool:
	var required_keys := ["ledges", "pitons", "ice_hazards", "metadata"]
	for key in required_keys:
		if not level_data.has(key):
			push_error("Missing required key: %s" % key)
			return false
	return true

## Check if all ledges are reachable from the bottom (simplified: assumes ledges are sorted by Y).
func _validate_reachability(level_data: Dictionary) -> bool:
	var ledges := level_data["ledges"]
	if ledges.size() == 0:
		return true  # No ledges to reach

	# Sort ledges by Y position (ascending)
	ledges.sort_custom(func(a, b): return a["position"].y - b["position"].y)

	var prev_y := 0.0  # Assume player starts at Y=0
	for ledge in ledges:
		var current_y := ledge["position"].y
		# Player can jump ~2.5 units vertically (adjust based on player_controller)
		if current_y - prev_y > 3.0:
			push_error("Unreachable ledge at Y=%.2f (prev Y=%.2f)" % [current_y, prev_y])
			return false
		prev_y = current_y

	return true

## Check for overlapping obstacles (AABB collision).
func _validate_no_overlaps(level_data: Dictionary) -> bool:
	var all_obstacles: Array = []
	all_obstacles += level_data["ledges"]
	all_obstacles += level_data["pitons"]
	all_obstacles += level_data["ice_hazards"]

	for i in range(all_obstacles.size()):
		for j in range(i + 1, all_obstacles.size()):
			var a := all_obstacles[i]
			var b := all_obstacles[j]
			if _aabb_overlap(a, b):
				push_error("Overlap between %s and %s" % [a["id"], b["id"]])
				return false
	return true

## Check if two AABB obstacles overlap.
func _aabb_overlap(a: Dictionary, b: Dictionary) -> bool:
	var a_pos := a["position"]
	var a_size := a["size"]
	var b_pos := b["position"]
	var b_size := b["size"]

	return (
		a_pos.x < b_pos.x + b_size.x and
		a_pos.x + a_size.x > b_pos.x and
		a_pos.y < b_pos.y + b_size.y and
		a_pos.y + a_size.y > b_pos.y
	)