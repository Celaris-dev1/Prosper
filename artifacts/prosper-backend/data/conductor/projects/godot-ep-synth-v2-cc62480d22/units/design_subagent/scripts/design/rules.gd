## Rules Engine for Design Validation
## Defines all game design rules as checkable conditions

class_name DesignRules

enum IssueSeverity { ERROR, WARNING, INFO }

class_name ValidationRule:
	var rule_id: String
	var description: String
	var severity: IssueSeverity
	var category: String
	var _condition: Callable

	func _init(rule_id: String, description: String, severity: IssueSeverity, category: String, condition: Callable):
		self.rule_id = rule_id
		self.description = description
		self.severity = severity
		self.category = category
		_condition = condition

	func check(context: Dictionary) -> bool:
		return _condition.call(context)

	func to_dict() -> Dictionary:
		return {
			"rule_id": rule_id,
			"description": description,
			"severity": severity,
			"category": category
		}

class_name ValidationIssue:
	var rule: ValidationRule
	var context: Dictionary
	var message: String

	func _init(rule: ValidationRule, context: Dictionary, message: String = ""):
		self.rule = rule
		self.context = context
		if message == "":
			self.message = "Validation failed for rule: %s" % rule.rule_id
		else:
			self.message = message

	func to_dict() -> Dictionary:
		return {
			"rule_id": rule.rule_id,
			"severity": rule.severity,
			"category": rule.category,
			"message": message,
			"context": context
		}

# Main Rules Container
var _rules: Array[ValidationRule] = []

func _init():
	_initialize_rules()

func _initialize_rules():
	# Wave Difficulty Rules
	_rules.append(ValidationRule.new(
		"wave_enemy_count_1_5",
		"Waves 1-5 must have <= 5 enemies",
		IssueSeverity.ERROR,
		"wave_difficulty",
		func(context: Dictionary) -> bool:
			var wave = context.get("wave_number", 0)
			var enemy_count = context.get("enemy_count", 0)
			return not (wave >= 1 and wave <= 5 and enemy_count > 5)
	))

	_rules.append(ValidationRule.new(
		"wave_enemy_count_6_10",
		"Waves 6-10 must have <= 8 enemies",
		IssueSeverity.ERROR,
		"wave_difficulty",
		func(context: Dictionary) -> bool:
			var wave = context.get("wave_number", 0)
			var enemy_count = context.get("enemy_count", 0)
			return not (wave >= 6 and wave <= 10 and enemy_count > 8)
	))

	_rules.append(ValidationRule.new(
		"wave_enemy_health_1_5",
		"Waves 1-5 enemy health multiplier must be 1.0",
		IssueSeverity.WARNING,
		"wave_difficulty",
		func(context: Dictionary) -> bool:
			var wave = context.get("wave_number", 0)
			var health_mult = context.get("enemy_health_multiplier", 1.0)
			return not (wave >= 1 and wave <= 5 and abs(health_mult - 1.0) > 0.01)
	))

	_rules.append(ValidationRule.new(
		"wave_spawn_rate_1_5",
		"Waves 1-5 spawn rate must be >= 1.9 seconds",
		IssueSeverity.WARNING,
		"wave_difficulty",
		func(context: Dictionary) -> bool:
			var wave = context.get("wave_number", 0)
			var spawn_rate = context.get("spawn_rate", 2.0)
			return not (wave >= 1 and wave <= 5 and spawn_rate < 1.9)
	))

	# Scoring Rules
	_rules.append(ValidationRule.new(
		"scoring_base_enemy",
		"Base enemy kill score must be 100",
		IssueSeverity.ERROR,
		"scoring",
		func(context: Dictionary) -> bool:
			var base_score = context.get("base_enemy_score", 0)
			return base_score == 100
	))

	_rules.append(ValidationRule.new(
		"scoring_multiplier_formula",
		"Score multiplier must be 1 + (wave_number * 0.1)",
		IssueSeverity.ERROR,
		"scoring",
		func(context: Dictionary) -> bool:
			var wave = context.get("wave_number", 0)
			var multiplier = context.get("score_multiplier", 0.0)
			var expected = 1.0 + (wave * 0.1)
			return abs(multiplier - expected) < 0.001
	))

	_rules.append(ValidationRule.new(
		"scoring_boss_kill",
		"Boss kill score must be 1000 + (wave_number * 100)",
		IssueSeverity.ERROR,
		"scoring",
		func(context: Dictionary) -> bool:
			var wave = context.get("wave_number", 0)
			var boss_score = context.get("boss_kill_score", 0)
			var expected = 1000 + (wave * 100)
			return boss_score == expected
	))

	# HUD Layout Rules
	_rules.append(ValidationRule.new(
		"hud_health_visibility",
		"Player health must always be visible",
		IssueSeverity.ERROR,
		"hud",
		func(context: Dictionary) -> bool:
			var health_visible = context.get("health_visible", false)
			return health_visible
	))

	_rules.append(ValidationRule.new(
		"hud_health_position",
		"Player health must be in top-left quadrant",
		IssueSeverity.WARNING,
		"hud",
		func(context: Dictionary) -> bool:
			var health_pos = context.get("health_position", Vector2.ZERO)
			var screen_size = context.get("screen_size", Vector2(1920, 1080))
			return (health_pos.x < screen_size.x / 2 and
					health_pos.y < screen_size.y / 2)
	))

	_rules.append(ValidationRule.new(
		"hud_score_position",
		"Score must be in top-right quadrant",
		IssueSeverity.WARNING,
		"hud",
		func(context: Dictionary) -> bool:
			var score_pos = context.get("score_position", Vector2.ZERO)
			var screen_size = context.get("screen_size", Vector2(1920, 1080))
			return (score_pos.x > screen_size.x / 2 and
					score_pos.y < screen_size.y / 2)
	))

	# Asset Reference Rules
	_rules.append(ValidationRule.new(
		"asset_enemy_sprite_exists",
		"Enemy sprite asset must exist",
		IssueSeverity.ERROR,
		"assets",
		func(context: Dictionary) -> bool:
			var enemy_sprite = context.get("enemy_sprite_path", "")
			return ResourceLoader.exists(enemy_sprite)
	))

	_rules.append(ValidationRule.new(
		"asset_player_sprite_exists",
		"Player sprite asset must exist",
		IssueSeverity.ERROR,
		"assets",
		func(context: Dictionary) -> bool:
			var player_sprite = context.get("player_sprite_path", "")
			return ResourceLoader.exists(player_sprite)
	))

func get_rules() -> Array[ValidationRule]:
	return _rules.duplicate()

func get_rules_by_category(category: String) -> Array[ValidationRule]:
	var result = []
	for rule in _rules:
		if rule.category == category:
			result.append(rule)
	return result

func add_custom_rule(rule: ValidationRule):
	_rules.append(rule)