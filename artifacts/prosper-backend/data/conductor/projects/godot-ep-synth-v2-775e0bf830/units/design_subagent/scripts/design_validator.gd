extends RefCounted
class_name DesignValidator

## Validates game design consistency against the design document
## Checks mechanics, assets, and progression systems

const DesignConstants = preload("res://scripts/design_constants.gd")

enum ValidationResult { OK, WARNING, ERROR }
enum ValidationCategory { MECHANICS, ASSETS, PROGRESSION, SCENES, BALANCE }

class ValidationIssue:
	var category: ValidationCategory
	var severity: ValidationResult
	var message: String
	var context: Dictionary = {}

	func _init(cat: ValidationCategory, sev: ValidationResult, msg: String, ctx: Dictionary = {}):
		category = cat
		severity = sev
		message = msg
		context = ctx

	func to_dict() -> Dictionary:
		return {
			"category": ValidationCategory.keys()[category],
			"severity": ValidationResult.keys()[severity],
			"message": message,
			"context": context
		}

var issues: Array[ValidationIssue] = []

func validate_all() -> Array:
	issues.clear()
	_validate_scenes()
	_validate_mechanics()
	_validate_progression()
	return [issue.to_dict() for issue in issues]

func _validate_scenes() -> void:
	var constants = DesignConstants.new()
	var scenes = constants.get_constants_dict()["scenes"]

	# Check scene files exist
	for scene_type in scenes:
		var path = scenes[scene_type]
		if not ResourceLoader.exists(path):
			issues.append(ValidationIssue.new(
				ValidationCategory.SCENES,
				ValidationResult.ERROR,
				"Missing scene file: %s" % path,
				{"scene_type": scene_type, "path": path}
			))

	# Check scene references in code (simulated - would need actual project scanning)
	# This is a placeholder for actual implementation that would parse .gd files
	pass

func _validate_mechanics() -> void:
	var constants = DesignConstants.new()
	var player = constants.get_constants_dict()["player"]
	var enemy = constants.get_constants_dict()["enemy"]

	# Validate player stats are reasonable
	if player["base_health"] <= 0:
		issues.append(ValidationIssue.new(
			ValidationCategory.MECHANICS,
			ValidationResult.ERROR,
			"Player base health must be positive",
			{"value": player["base_health"]}
		))

	if player["base_speed"] <= 0:
		issues.append(ValidationIssue.new(
			ValidationCategory.MECHANICS,
			ValidationResult.ERROR,
			"Player base speed must be positive",
			{"value": player["base_speed"]}
		))

	if player["base_damage"] <= 0:
		issues.append(ValidationIssue.new(
			ValidationCategory.MECHANICS,
			ValidationResult.ERROR,
			"Player base damage must be positive",
			{"value": player["base_damage"]}
		))

	if player["base_fire_rate"] <= 0:
		issues.append(ValidationIssue.new(
			ValidationCategory.MECHANICS,
			ValidationResult.ERROR,
			"Player base fire rate must be positive",
			{"value": player["base_fire_rate"]}
		))

	# Validate enemy stats
	if enemy["base_health"] <= 0:
		issues.append(ValidationIssue.new(
			ValidationCategory.MECHANICS,
			ValidationResult.ERROR,
			"Enemy base health must be positive",
			{"value": enemy["base_health"]}
		))

	if enemy["base_speed"] <= 0:
		issues.append(ValidationIssue.new(
			ValidationCategory.MECHANICS,
			ValidationResult.ERROR,
			"Enemy base speed must be positive",
			{"value": enemy["base_speed"]}
		))

	if enemy["base_damage"] <= 0:
		issues.append(ValidationIssue.new(
			ValidationCategory.MECHANICS,
			ValidationResult.ERROR,
			"Enemy base damage must be positive",
			{"value": enemy["base_damage"]}
		))

	# Validate spawn distance
	var spawn_dist = enemy["spawn_distance"]
	if spawn_dist < DesignConstants.MIN_ENEMY_SPAWN_DISTANCE:
		issues.append(ValidationIssue.new(
			ValidationCategory.MECHANICS,
			ValidationResult.WARNING,
			"Enemy spawn distance below recommended minimum",
			{"value": spawn_dist, "min": DesignConstants.MIN_ENEMY_SPAWN_DISTANCE}
		))
	elif spawn_dist > DesignConstants.MAX_ENEMY_SPAWN_DISTANCE:
		issues.append(ValidationIssue.new(
			ValidationCategory.MECHANICS,
			ValidationResult.WARNING,
			"Enemy spawn distance above recommended maximum",
			{"value": spawn_dist, "max": DesignConstants.MAX_ENEMY_SPAWN_DISTANCE}
		))

func _validate_progression() -> void:
	var constants = DesignConstants.new()
	var progression = constants.get_constants_dict()["progression"]
	var wave = constants.get_constants_dict()["wave"]

	# Validate upgrade cost multiplier
	if progression["upgrade_cost_multiplier"] <= 1.0:
		issues.append(ValidationIssue.new(
			ValidationCategory.PROGRESSION,
			ValidationResult.WARNING,
			"Upgrade cost multiplier should be > 1.0 for meaningful progression",
			{"value": progression["upgrade_cost_multiplier"]}
		))

	# Validate wave difficulty multiplier
	if wave["difficulty_multiplier"] <= 1.0:
		issues.append(ValidationIssue.new(
			ValidationCategory.PROGRESSION,
			ValidationResult.WARNING,
			"Wave difficulty multiplier should be > 1.0 for increasing difficulty",
			{"value": wave["difficulty_multiplier"]}
		))

	# Validate score values
	if progression["score_per_enemy"] <= 0:
		issues.append(ValidationIssue.new(
			ValidationCategory.PROGRESSION,
			ValidationResult.ERROR,
			"Score per enemy must be positive",
			{"value": progression["score_per_enemy"]}
		))

	if progression["score_per_boss"] <= progression["score_per_enemy"]:
		issues.append(ValidationIssue.new(
			ValidationCategory.PROGRESSION,
			ValidationResult.WARNING,
			"Boss score should be greater than regular enemy score",
			{
				"boss_score": progression["score_per_boss"],
				"enemy_score": progression["score_per_enemy"]
			}
		))

func get_issues_by_category(category: ValidationCategory) -> Array:
	var result: Array = []
	for issue in issues:
		if issue.category == category:
			result.append(issue.to_dict())
	return result

func get_issues_by_severity(severity: ValidationResult) -> Array:
	var result: Array = []
	for issue in issues:
		if issue.severity == severity:
			result.append(issue.to_dict())
	return result

func has_errors() -> bool:
	for issue in issues:
		if issue.severity == ValidationResult.ERROR:
			return true
	return false

func has_warnings() -> bool:
	for issue in issues:
		if issue.severity == ValidationResult.WARNING:
			return true
	return false