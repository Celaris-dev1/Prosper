extends RefCounted

## Scene loader with dependency checking and error handling

const SceneValidator = preload("res://scripts/integration_pass/validator.gd")
signal scene_loaded(scene: Node)
signal load_failed(error: String)

var _validator: SceneValidator

func _init():
	_validator = SceneValidator.new()

func load_scene(scene_path: String, parent: Node = null) -> Node:
	var validation = _validator.validate_scene(scene_path)
	if validation != SceneValidator.ValidationResult.OK:
		load_failed.emit(_validation_to_string(validation))
		return null

	var scene = preload(scene_path)
	if scene == null:
		load_failed.emit("Failed to preload scene: %s" % scene_path)
		return null

	var instance = scene.instantiate()
	if parent != null:
		parent.add_child(instance)
	scene_loaded.emit(instance)
	return instance

func _validation_to_string(result: int) -> String:
	match result:
		SceneValidator.ValidationResult.OK:
			return "Validation passed"
		SceneValidator.ValidationResult.MISSING_SCENE:
			return "Scene file missing"
		SceneValidator.ValidationResult.MISSING_NODE:
			return "Node reference missing"
		SceneValidator.ValidationResult.CIRCULAR_DEP:
			return "Circular dependency detected"
		SceneValidator.ValidationResult.INVALID_SIGNAL:
			return "Invalid signal connection"
		_:
			return "Unknown validation error"

func load_scene_async(scene_path: String, parent: Node = null) -> void:
	var validation = _validator.validate_scene(scene_path)
	if validation != SceneValidator.ValidationResult.OK:
		load_failed.emit(_validation_to_string(validation))
		return

	var scene = preload(scene_path)
	if scene == null:
		load_failed.emit("Failed to preload scene: %s" % scene_path)
		return

	var instance = scene.instantiate()
	if parent != null:
		parent.add_child(instance)
	scene_loaded.emit(instance)