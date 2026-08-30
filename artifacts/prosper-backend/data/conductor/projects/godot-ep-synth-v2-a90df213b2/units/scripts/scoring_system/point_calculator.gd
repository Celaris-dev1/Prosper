extends RefCounted
class_name PointCalculator

# Calculates points for various game events
# Uses constants from the scoring system

const ComboTracker = preload("res://scripts/scoring_system/combo_tracker.gd")
const Constants := preload("res://scripts/scoring_system/constants.gd")

@export var combo_tracker: ComboTracker

func _init(combo_tracker_node: ComboTracker = null):
	combo_tracker = combo_tracker_node
	if combo_tracker == null:
		combo_tracker = ComboTracker.new()

func calculate_enemy_kill_points(enemy_type: String = "default") -> int:
	var base_points := Constants.BASE_ENEMY_KILL_SCORE
	match enemy_type:
		"small":
			base_points = int(base_points * 0.5)
		"medium":
			base_points = base_points
		"large":
			base_points = int(base_points * 1.5)
		"boss_minion":
			base_points = int(base_points * 2.0)
		_:
			pass

	var combo_multiplier := combo_tracker.get_current_multiplier()
	var total_points := int(base_points * combo_multiplier)
	return _validate_score(total_points)

func calculate_pickup_points(pickup_type: String = "default") -> int:
	var base_points := Constants.BASE_PICKUP_SCORE
	match pickup_type:
		"health":
			base_points = int(base_points * 0.5)
		"shield":
			base_points = int(base_points * 0.75)
		"weapon":
			base_points = int(base_points * 1.5)
		"special":
			base_points = int(base_points * 2.0)
		_:
			pass

	var combo_multiplier := combo_tracker.get_current_multiplier()
	var total_points := int(base_points * combo_multiplier)
	return _validate_score(total_points)

func calculate_boss_defeat_points(boss_type: String = "default") -> int:
	var base_points := Constants.BASE_BOSS_DEFEAT_SCORE
	match boss_type:
		"mini_boss":
			base_points = int(base_points * 0.5)
		"main_boss":
			base_points = base_points
		"final_boss":
			base_points = int(base_points * 2.0)
		_:
			pass

	# Boss defeats don't use combo multiplier
	return _validate_score(base_points)

func calculate_simultaneous_kill_points(enemy_count: int, enemy_type: String = "default") -> int:
	if enemy_count <= 0:
		return 0

	var single_kill_points := calculate_enemy_kill_points(enemy_type)
	var total_points := single_kill_points * enemy_count

	# Apply bonus for simultaneous kills
	var bonus_multiplier := 1.0 + (0.1 * min(enemy_count, 5))
	total_points = int(total_points * bonus_multiplier)

	return _validate_score(total_points)

func _validate_score(points: int) -> int:
	# Prevent score overflow and negative values
	points = max(points, Constants.MIN_SCORE)
	points = min(points, Constants.MAX_SCORE)
	return points