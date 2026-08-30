class_name DesignValidator
extends RefCounted

## Constants
const ERROR_MISSING_SCENE := "MissingSceneError"
const ERROR_INVALID_TYPE := "InvalidTypeError"
const ERROR_PRIORITY_MISMATCH := "PriorityMismatchError"
const ERROR_DUPLICATE_ASSET := "DuplicateAssetError"

## Signals
signal validation_error(error_type: String, message: String, details: Dictionary)
signal validation_warning(warning_type: String, message: String, details: Dictionary)

## Public API

## Validates the entire design against the scene plan and backlog.
## Returns `true` if valid, `false` otherwise.
func validate(scene_plan: Dictionary, backlog: Array, assets: Array) -> bool:
	var errors := []
	var warnings := []

	# Validate scene keys
	var scene_errors := _validate_scene_keys(scene_plan)
	errors += scene_errors

	# Validate scene types
	var type_errors := _validate_scene_types(scene_plan)
	errors += type_errors

	# Validate backlog alignment
	var priority_errors := _validate_priorities(scene_plan, backlog)
	errors += priority_errors

	# Validate assets
	var asset_errors := _validate_assets(assets)
	errors += asset_errors

	# Emit all errors
	for error in errors:
		validation_error.emit(error.type, error.message, error.details)

	for warning in warnings:
		validation_warning.emit(warning.type, warning.message, warning.details)

	return errors.is_empty()

## Validates that all scene references in dependencies exist.
func _validate_scene_keys(scene_plan: Dictionary) -> Array:
	var errors := []
	var scene_ids := scene_plan.get("scenes", []).map(func(scene): return scene.get("id"))

	for scene in scene_plan.get("scenes", []):
		var deps := scene.get("dependencies", [])
		for dep_id in deps:
			if not scene_ids.has(dep_id):
				errors.append({
					"type": ERROR_MISSING_SCENE,
					"message": "Scene dependency not found: %s" % dep_id,
					"details": {"scene_id": scene.get("id"), "missing_dependency": dep_id}
				})
	return errors

## Validates scene types against allowed types.
func _validate_scene_types(scene_plan: Dictionary) -> Array:
	var errors := []
	var allowed_types := ["Node2D", "CharacterBody2D", "Area2D", "RigidBody2D", "CanvasLayer", "Control"]
	for scene in scene_plan.get("scenes", []):
		var scene_type := scene.get("type", "")
		if not allowed_types.has(scene_type):
			errors.append({
				"type": ERROR_INVALID_TYPE,
				"message": "Invalid scene type: %s" % scene_type,
				"details": {"scene_id": scene.get("id"), "invalid_type": scene_type}
			})
	return errors

## Validates that scene priorities match backlog priorities.
func _validate_priorities(scene_plan: Dictionary, backlog: Array) -> Array:
	var errors := []
	var backlog_map := {}
	for item in backlog:
		backlog_map[item.get("id")] = item.get("priority", 0)

	for scene in scene_plan.get("scenes", []):
		var scene_id := scene.get("id")
		var scene_priority := scene.get("priority", 0)
		if backlog_map.has(scene_id):
			var backlog_priority := backlog_map[scene_id]
			if scene_priority != backlog_priority:
				errors.append({
					"type": ERROR_PRIORITY_MISMATCH,
					"message": "Priority mismatch for scene: %s" % scene_id,
					"details": {
						"scene_id": scene_id,
						"scene_priority": scene_priority,
						"backlog_priority": backlog_priority
					}
				})
	return errors

## Validates asset list for duplicates and required fields.
func _validate_assets(assets: Array) -> Array:
	var errors := []
	var asset_ids := []
	for asset in assets:
		var asset_id := asset.get("id")
		if asset_ids.has(asset_id):
			errors.append({
				"type": ERROR_DUPLICATE_ASSET,
				"message": "Duplicate asset ID: %s" % asset_id,
				"details": {"asset_id": asset_id}
			})
		asset_ids.append(asset_id)

		# Check required fields
		if not asset.has("type") or not asset.has("path"):
			errors.append({
				"type": ERROR_INVALID_TYPE,
				"message": "Asset missing required fields: %s" % asset_id,
				"details": {"asset_id": asset_id, "missing_fields": ["type", "path"]}
			})
	return errors