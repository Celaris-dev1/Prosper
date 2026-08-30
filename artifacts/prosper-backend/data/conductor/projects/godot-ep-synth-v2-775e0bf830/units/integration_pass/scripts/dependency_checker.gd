extends RefCounted

## DependencyChecker: Validates scene dependencies and circular references at runtime.
## Exports:
##   - check_dependencies(node: Node) -> bool
##   - find_circular_dependencies(start_node: Node) -> Array[Dictionary]

const IntegrationConstants := preload("res://scripts/integration_constants.gd")

## Cache for visited nodes to detect circular dependencies
var _visited_nodes := {}
var _current_path := []

## Check all dependencies for a given node (scene tree root or sub-node)
## Returns true if all dependencies are satisfied, false otherwise
func check_dependencies(node: Node) -> bool:
	var all_ok := true
	_visited_nodes.clear()
	_current_path.clear()

	# Validate node and its children recursively
	if not _validate_node(node):
		all_ok = false

	# Check for circular dependencies
	var circular := find_circular_dependencies(node)
	if circular.size() > 0:
		IntegrationConstants.log_error("Circular dependencies detected: %s" % [circular])
		all_ok = false

	return all_ok

## Validate a single node and its immediate dependencies
func _validate_node(node: Node) -> bool:
	var valid := true

	# Skip null nodes
	if node == null:
		return false

	# Check if node is already visited in current path (circular)
	if _current_path.has(node):
		IntegrationConstants.log_error("Circular dependency detected at node: %s" % [node.name])
		return false

	# Mark as visited in current path
	_current_path.append(node)

	# Check script dependencies
	if node.get_script() != null:
		var script := node.get_script()
		if not _validate_script(script):
			valid = false

	# Check child nodes
	for child in node.get_children():
		if not _validate_node(child):
			valid = false

	# Remove from current path when backtracking
	_current_path.erase(node)

	return valid

## Validate a script's dependencies
func _validate_script(script: Script) -> bool:
	var valid := true

	# Check if script has any missing dependencies
	# Note: In Godot, we can't directly check script dependencies at runtime,
	# but we can check if the script is loaded and has no load errors
	if script == null:
		return false

	if script.resource_path == "":
		IntegrationConstants.log_error("Script has no resource path")
		return false

	return valid

## Find circular dependencies starting from a node
## Returns array of dictionaries with 'path' and 'node' info
func find_circular_dependencies(start_node: Node) -> Array:
	var circular_deps := []
	_visited_nodes.clear()
	_current_path.clear()

	_find_circular(start_node, circular_deps)

	return circular_deps

## Recursive helper to find circular dependencies
func _find_circular(node: Node, circular_deps: Array) -> void:
	if node == null:
		return

	# If node is in current path, we found a circular dependency
	if _current_path.has(node):
		var cycle_start_idx := _current_path.find(node)
		var cycle_path := _current_path.slice(cycle_start_idx)
		var cycle_info := {
			"path": [n.name for n in cycle_path],
			"nodes": cycle_path
		}
		if not circular_deps.has(cycle_info):
			circular_deps.append(cycle_info)
		return

	# If already fully visited, skip
	if _visited_nodes.has(node):
		return

	# Mark as visited in current path
	_current_path.append(node)

	# Visit children
	for child in node.get_children():
		_find_circular(child, circular_deps)

	# Mark as fully visited
	_visited_nodes[node] = true

	# Remove from current path when backtracking
	_current_path.erase(node)