extends RefCounted

class_name DependencyGraph

## Dependency Graph Builder and Analyzer
## Tracks and validates dependencies between scenes, scripts, and resources.

signal dependency_error(error_code: int, message: String, details: Dictionary)
signal circular_dependency_detected(nodes: Array)

var dependencies: Dictionary = {}
var reverse_dependencies: Dictionary = {}
var circular_dependencies: Array[Array] = []
var max_depth: int = 0

## Add a dependency from source to target
func add_dependency(source: String, target: String, type: ValidationConstants.DependencyType) -> void:
	if not dependencies.has(source):
		dependencies[source] = []
	dependencies[source].append({"target": target, "type": type})

	if not reverse_dependencies.has(target):
		reverse_dependencies[target] = []
	reverse_dependencies[target].append({"source": source, "type": type})

## Check for circular dependencies starting from a node
func check_circular_dependencies(start_node: String, current_path: Array = []) -> Array[Array]:
	var new_path := current_path.duplicate()
	new_path.append(start_node)

	# Check if we've looped back to a node in the current path
	if start_node in current_path:
		circular_dependencies.append(new_path)
		circular_dependency_detected.emit(new_path)
		return [new_path]

	var circular_paths: Array[Array] = []

	if dependencies.has(start_node):
		for dep in dependencies[start_node]:
			var target := dep["target"]
			if target not in new_path or new_path.size() <= ValidationConstants.MAX_CIRCULAR_DEPENDENCY_DEPTH:
				circular_paths += check_circular_dependencies(target, new_path)

	return circular_paths

## Get all dependencies of a node (direct and transitive)
func get_all_dependencies(node: String) -> Array:
	var all_deps: Array = []
	var visited: Dictionary = {}

	var stack := [node]
	visited[node] = true

	while stack.size() > 0:
		var current := stack.pop_back()
		if dependencies.has(current):
			for dep in dependencies[current]:
				var target := dep["target"]
				if not visited.has(target):
					visited[target] = true
					all_deps.append(target)
					stack.append(target)

	return all_deps

## Get dependency depth for a node
func get_dependency_depth(node: String) -> int:
	if not dependencies.has(node):
		return 0

	var depth := 0
	var current_level := [node]
	var visited: Dictionary = {node: true}

	while current_level.size() > 0:
		depth += 1
		var next_level: Array = []
		for current in current_level:
			if dependencies.has(current):
				for dep in dependencies[current]:
					var target := dep["target"]
					if not visited.has(target):
						visited[target] = true
						next_level.append(target)
		current_level = next_level

	return depth

## Validate dependency graph against thresholds
func validate() -> Array:
	var errors: Array = []

	# Check for circular dependencies
	for node in dependencies.keys():
		if node not in circular_dependencies:
			check_circular_dependencies(node)

	if circular_dependencies.size() > 0:
		for circle in circular_dependencies:
			errors.append({
				"code": ValidationConstants.ValidationErrorCode.ERR_CIRCULAR_DEPENDENCY,
				"message": "Circular dependency detected",
				"details": {"nodes": circle}
			})

	# Check dependency depth
	for node in dependencies.keys():
		var depth := get_dependency_depth(node)
		if depth > ValidationConstants.MAX_SCENE_DEPENDENCY_DEPTH:
			errors.append({
				"code": ValidationConstants.ValidationErrorCode.ERR_MISSING_DEPENDENCY,
				"message": "Dependency depth exceeds maximum",
				"details": {
					"node": node,
					"depth": depth,
					"max_allowed": ValidationConstants.MAX_SCENE_DEPENDENCY_DEPTH
				}
			})

	# Check for forbidden circular pairs
	for pair in ValidationConstants.FORBIDDEN_CIRCULAR_PAIRS:
		var a := pair[0]
		var b := pair[1]
		if (dependencies.has(a) and b in get_all_dependencies(a)) or \
		   (dependencies.has(b) and a in get_all_dependencies(b)):
			errors.append({
				"code": ValidationConstants.ValidationErrorCode.ERR_CIRCULAR_DEPENDENCY,
				"message": "Forbidden circular dependency pair detected",
				"details": {"nodes": [a, b]}
			})

	return errors

## Clear the graph
func clear() -> void:
	dependencies.clear()
	reverse_dependencies.clear()
	circular_dependencies.clear()
	max_depth = 0