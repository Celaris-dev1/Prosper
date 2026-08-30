extends RefCounted

class_name SceneKeyChecker

## Scene Key Validator
## Ensures all scene keys match frontend requirements and design document.

signal validation_error(error_code: int, message: String, details: Dictionary)
signal validation_complete(valid: bool, errors: Array)

var scene_keys: Array = []
var validation_errors: Array = []

## Add a scene key to validate
func add_scene_key(key: String) -> void:
	scene_keys.append(key)

## Validate all scene keys against design rules
func validate_scene_keys() -> Array:
	validation_errors.clear()
	var errors: Array = []

	# Check for required scene keys
	for required_key in ValidationConstants.REQUIRED_SCENE_KEYS:
		if required_key not in scene_keys:
			var error := {
				"code": ValidationConstants.ValidationErrorCode.ERR_MISSING_SCENE,
				"message": "Required scene key missing",
				"details": {"required_key": required_key}
			}
			errors.append(error)
			validation_error.emit(
				error["code"],
				error["message"],
				error["details"]
			)

	# Check each scene key for validity
	for key in scene_keys:
		# Check pattern
		var pattern := RegEx.new()
		pattern.compile(ValidationConstants.SCENE_KEY_PATTERN)
		if not pattern.search(key):
			var error := {
				"code": ValidationConstants.ValidationErrorCode.ERR_INVALID_SCENE_KEY,
				"message": "Scene key does not match pattern",
				"details": {
					"key": key,
					"pattern": ValidationConstants.SCENE_KEY_PATTERN
				}
			}
			errors.append(error)
			validation_error.emit(
				error["code"],
				error["message"],
				error["details"]
			)

		# Check length
		if key.length() > ValidationConstants.SCENE_KEY_MAX_LENGTH:
			var error := {
				"code": ValidationConstants.ValidationErrorCode.ERR_INVALID_SCENE_KEY,
				"message": "Scene key exceeds maximum length",
				"details": {
					"key": key,
					"length": key.length(),
					"max_length": ValidationConstants.SCENE_KEY_MAX_LENGTH
				}
			}
			errors.append(error)
			validation_error.emit(
				error["code"],
				error["message"],
				error["details"]
			)

		# Check prefix
		var has_valid_prefix := false
		for prefix in ValidationConstants.ALLOWED_SCENE_PREFIXES:
			if key.begins_with(prefix):
				has_valid_prefix = true
				break
		if not has_valid_prefix:
			var error := {
				"code": ValidationConstants.ValidationErrorCode.ERR_INVALID_SCENE_KEY,
				"message": "Scene key does not have valid prefix",
				"details": {
					"key": key,
					"allowed_prefixes": ValidationConstants.ALLOWED_SCENE_PREFIXES
				}
			}
			errors.append(error)
			validation_error.emit(
				error["code"],
				error["message"],
				error["details"]
			)

	# Check for duplicates
	var seen_keys: Dictionary = {}
	for key in scene_keys:
		if seen_keys.has(key):
			var error := {
				"code": ValidationConstants.ValidationErrorCode.ERR_DUPLICATE_SCENE_KEY,
				"message": "Duplicate scene key detected",
				"details": {"key": key}
			}
			errors.append(error)
			validation_error.emit(
				error["code"],
				error["message"],
				error["details"]
			)
		else:
			seen_keys[key] = true

	validation_errors = errors
	validation_complete.emit(errors.size() == 0, errors)
	return errors

## Get all validation errors
func get_validation_errors() -> Array:
	return validation_errors

## Clear all scene keys and errors
func clear() -> void:
	scene_keys.clear()
	validation_errors.clear()