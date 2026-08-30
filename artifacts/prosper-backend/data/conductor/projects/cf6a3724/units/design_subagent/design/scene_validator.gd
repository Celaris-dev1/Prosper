extends RefCounted

## SceneValidator: Validates Godot scene files for structural consistency.
## Checks node types, required children, and expected properties.

const ERROR_MISSING_NODE := "MISSING_NODE"
const ERROR_WRONG_TYPE := "WRONG_TYPE"
const ERROR_MISSING_PROPERTY := "MISSING_PROPERTY"
const ERROR_DUPLICATE_NAME := "DUPLICATE_NAME"

var errors: Array[Dictionary] = []

## Public API

## Validates a scene tree against a schema.
## @param scene_root: The root Node of the scene to validate.
## @param schema: Dictionary describing expected structure.
##   - keys: Node paths (e.g., "Paddle", "BrickContainer/Brick")
##   - values: Dictionary with:
##     - type: String (e.g., "Paddle", "Brick", "Area2D")
##     - required_children: Array of child paths
##     - required_properties: Array of property names
func validate_scene(scene_root: Node, schema: Dictionary) -> Array[Dictionary]:
	errors.clear()
	_validate_node(scene_root, "", schema)
	return errors.duplicate()

## Validates a single node against schema expectations.
func _validate_node(node: Node, path: String, schema: Dictionary) -> void:
	var node_schema := schema.get(path, null)
	if node_schema != null:
		# Check type
		if node_schema.has("type"):
			var expected_type := node_schema["type"]
			if node.get_class() != expected_type:
				errors.append({
					"path": path,
					"code": ERROR_WRONG_TYPE,
					"message": "Expected type '%s' but found '%s'" % [expected_type, node.get_class()],
					"expected": expected_type,
					"actual": node.get_class()
				})

		# Check required properties
		if node_schema.has("required_properties"):
			for prop in node_schema["required_properties"]:
				if not node.has_method("get_%s" % prop) and not node.has_node(prop):
					# For properties, we check via get() or direct access
					var prop_exists := false
					if node.has_method("get"):
						prop_exists = node.get(prop) != null
					else:
						# Try direct property access via get_indexed/get_keys
						var props = node.get_property_list()
						for p in props:
							if p.name == prop:
								prop_exists = true
								break
					if not prop_exists:
						errors.append({
							"path": path,
							"code": ERROR_MISSING_PROPERTY,
							"message": "Missing required property '%s'" % prop,
							"expected": prop,
							"actual": null
						})

	# Check required children
	if node_schema != null and node_schema.has("required_children"):
		for child_path in node_schema["required_children"]:
			var child_node := node.get_node_or_null(child_path)
			if child_node == null:
				errors.append({
					"path": "%s/%s" % [path, child_path],
					"code": ERROR_MISSING_NODE,
					"message": "Required child node '%s' not found" % child_path,
					"expected": child_path,
					"actual": null
				})
			else:
				_validate_node(child_node, "%s/%s" % [path, child_path], schema)

	# Recursively validate all children
	for child in node.get_children():
		var child_path_str := "%s/%s" % [path, child.name] if path != "" else child.name
		_validate_node(child, child_path_str, schema)

## Validates that all nodes in a path exist in the scene.
func validate_node_path(scene_root: Node, path: String) -> bool:
	var current := scene_root
	var parts := path.split("/")
	for part in parts:
		if part == "":
			continue
		current = current.get_node_or_null(part)
		if current == null:
			return false
	return true

## Gets all nodes of a specific type in the scene.
func get_nodes_of_type(scene_root: Node, type_name: String) -> Array[Node]:
	var result := []
	_add_nodes_of_type(scene_root, type_name, result)
	return result

func _add_nodes_of_type(node: Node, type_name: String, result: Array) -> void:
	if node.get_class() == type_name:
		result.append(node)
	for child in node.get_children():
		_add_nodes_of_type(child, type_name, result)