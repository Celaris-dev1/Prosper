extends RefCounted

## AssetChecker: Validates asset paths and references in the project.
## Checks for missing files, incorrect types, and broken references.

const ASSET_TYPE_SCENE := "scene"
const ASSET_TYPE_SCRIPT := "script"
const ASSET_TYPE_TEXTURE := "texture"
const ASSET_TYPE_AUDIO := "audio"
const ASSET_TYPE_FONT := "font"

const ERROR_MISSING_ASSET := "MISSING_ASSET"
const ERROR_WRONG_ASSET_TYPE := "WRONG_ASSET_TYPE"
const ERROR_BROKEN_REFERENCE := "BROKEN_REFERENCE"

var errors: Array[Dictionary] = []

## Validates a list of asset paths.
## @param asset_paths: Array of asset paths to check.
## @param base_path: Base project path (default: "res://").
func validate_assets(asset_paths: Array[String], base_path: String = "res://") -> Array[Dictionary]:
	errors.clear()
	for path in asset_paths:
		_validate_asset(path, base_path)
	return errors.duplicate()

func _validate_asset(path: String, base_path: String) -> void:
	var full_path := "%s%s" % [base_path, path]
	if not ResourceLoader.exists(full_path):
		errors.append({
			"path": path,
			"code": ERROR_MISSING_ASSET,
			"message": "Asset not found: %s" % full_path,
			"expected": full_path,
			"actual": null
		})
		return

	var resource := ResourceLoader.load(full_path)
	if resource == null:
		errors.append({
			"path": path,
			"code": ERROR_MISSING_ASSET,
			"message": "Failed to load asset: %s" % full_path,
			"expected": full_path,
			"actual": null
		})
		return

## Validates that a resource is of the expected type.
## @param path: Path to the asset.
## @param expected_type: Expected resource type (e.g., "Texture2D", "AudioStream").
func validate_asset_type(path: String, expected_type: String, base_path: String = "res://") -> bool:
	var full_path := "%s%s" % [base_path, path]
	if not ResourceLoader.exists(full_path):
		return false

	var resource := ResourceLoader.load(full_path)
	if resource == null:
		return false

	return resource.get_class() == expected_type

## Checks all resource references in a node for validity.
## @param node: The node to check.
## @param base_path: Base project path.
func check_node_resources(node: Node, base_path: String = "res://") -> Array[Dictionary]:
	var local_errors := []
	_check_node_resources(node, base_path, local_errors)
	return local_errors

func _check_node_resources(node: Node, base_path: String, errors: Array) -> void:
	# Check all properties that might contain resource references
	var props := node.get_property_list()
	for prop in props:
		var prop_name := prop.name
		var prop_type := prop.type
		# Check for Resource type properties
		if prop_type == TYPE_OBJECT and prop.hint == PROPERTY_HINT_RESOURCE_TYPE:
			var resource := node.get(prop_name)
			if resource != null and resource is Resource:
				var resource_path := resource.resource_path
				if resource_path != "" and not ResourceLoader.exists(resource_path):
					errors.append({
						"node": node.get_path(),
						"property": prop_name,
						"code": ERROR_BROKEN_REFERENCE,
						"message": "Broken resource reference: %s" % resource_path,
						"expected": resource_path,
						"actual": null
					})

	# Recursively check children
	for child in node.get_children():
		_check_node_resources(child, base_path, errors)

## Gets all assets of a specific type in the project.
func get_assets_of_type(type_name: String, base_path: String = "res://") -> Array[String]:
	var result := []
	var dir := DirAccess.open(base_path)
	if dir == null:
		return result

	_dir = dir.open(base_path)
	_find_assets_of_type(dir, "", type_name, result)
	return result

func _find_assets_of_type(dir: DirAccess, current_path: String, type_name: String, result: Array) -> void:
	dir.list_dir_begin()
	var file_name := dir.get_next()
	while file_name != "":
		if dir.current_is_dir():
			var new_path := "%s/%s" % [current_path, file_name] if current_path != "" else file_name
			_find_assets_of_type(dir, new_path, type_name, result)
		else:
			var full_path := "%s/%s" % [current_path, file_name] if current_path != "" else file_name
			var resource := ResourceLoader.load(full_path)
			if resource != null and resource.get_class() == type_name:
				result.append(full_path)
		file_name = dir.get_next()
	dir.list_dir_end()