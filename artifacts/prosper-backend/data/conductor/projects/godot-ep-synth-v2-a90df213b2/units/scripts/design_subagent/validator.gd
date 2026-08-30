## Design Validator
## Core validation logic that applies rules to game state

class_name DesignValidator

const DesignRules = preload("res://scripts/design_subagent/rules.gd")
signal validation_complete(issues: Array)
signal issue_found(issue: ValidationIssue)

var _rules: Array[ValidationRule] = []
var _custom_context: Dictionary = {}

func _init():
	var rules_engine = DesignRules.new()
	_rules = rules_engine.get_rules()

func add_rules_from_gdd():
	# Already loaded in _init, but can be called to reload
	var rules_engine = DesignRules.new()
	_rules = rules_engine.get_rules()

func add_custom_rule(rule: ValidationRule):
	_rules.append(rule)

func set_context(key: String, value):
	_custom_context[key] = value

func validate_game_state(game_state: Dictionary) -> Array[ValidationIssue]:
	var issues = []
	var context = _merge_contexts(game_state)

	for rule in _rules:
		if not rule.check(context):
			var issue = ValidationIssue.new(rule, context)
			issues.append(issue)
			emit_signal("issue_found", issue)

	emit_signal("validation_complete", issues)
	return issues

func validate_specific_category(category: String, game_state: Dictionary) -> Array[ValidationIssue]:
	var issues = []
	var context = _merge_contexts(game_state)
	var category_rules = []

	for rule in _rules:
		if rule.category == category:
			category_rules.append(rule)

	for rule in category_rules:
		if not rule.check(context):
			var issue = ValidationIssue.new(rule, context)
			issues.append(issue)
			emit_signal("issue_found", issue)

	return issues

func _merge_contexts(game_state: Dictionary) -> Dictionary:
	var context = game_state.duplicate()
	for key in _custom_context:
		context[key] = _custom_context[key]
	return context

func get_rule_by_id(rule_id: String) -> ValidationRule:
	for rule in _rules:
		if rule.rule_id == rule_id:
			return rule
	return null

func get_all_rules() -> Array[ValidationRule]:
	return _rules.duplicate()