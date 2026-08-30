extends RefCounted

## Validation utilities for scene dependencies and node references

enum ValidationResult { OK, MISSING_SCENE, MISSING_NODE, CIRCULAR_DEP, INVALID_SIGNAL }

class_name SceneValidator

var _visited: Dictionary = {}
var _current_path: Array = []

func validate_scene(scene_path: String) -> ValidationResult:
	_visited.clear()
	_current_path.clear()
	var result = _validate_scene_recursive(scene_path)
	_visited.clear()
	_current_path.clear()
	return result

func _validate_scene_recursive(scene_path: String) -> ValidationResult:
	if _visited.has(scene_path):
		return ValidationResult.CIRCULAR_DEP

	_visited[scene_path] = true
	_current_path.append(scene_path)

	var scene = preload(scene_path)
	if scene == null:
		return ValidationResult.MISSING_SCENE

	if scene is PackedScene:
		var root = scene.instantiate()
		var dep_result = _validate_node_tree(root)
		root.queue_free()
		if dep_result != ValidationResult.OK:
			return dep_result

	_visited.erase(scene_path)
	_current_path.pop_back()
	return ValidationResult.OK

func _validate_node_tree(node: Node) -> ValidationResult:
	for child in node.get_children():
		var child_result = _validate_node_tree(child)
		if child_result != ValidationResult.OK:
			return child_result

		if child is Node2D or child is Control:
			for signal in child.get_signal_list():
				for connection in child.get_signal_connection_list(signal.name):
					var target = connection.get("target")
					if target == null:
						return ValidationResult.INVALID_SIGNAL

	return ValidationResult.OK

func validate_node_reference(node: Node, path: NodePath) -> ValidationResult:
	if not node.has_node(path):
		return ValidationResult.MISSING_NODE
	return ValidationResult.OK

func validate_signal_connection(node: Node, signal: String, target: Node, method: String) -> ValidationResult:
	if not node.is_connected(signal, target, method):
		return ValidationResult.INVALID_SIGNAL
	return ValidationResult.OK