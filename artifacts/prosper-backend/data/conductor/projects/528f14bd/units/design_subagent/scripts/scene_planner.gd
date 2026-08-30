class_name ScenePlanner
extends RefCounted

## Generates and updates the scene hierarchy plan for Godot Block Breaker.
## Ensures all scenes are accounted for and dependencies are resolvable.

## Public API

## Generates a new scene plan from a list of scene definitions.
func generate_plan(scenes: Array) -> Dictionary:
	var plan := {
		"scenes": [],
		"metadata": {
			"version": "1.0",
			"generated_at": Time.get_unix_time_from_system(),
			"game_title": "Godot Block Breaker"
		}
	}

	for scene in scenes:
		plan["scenes"].append(_normalize_scene(scene))

	# Sort by priority (ascending)
	plan["scenes"].sort_custom(func(a, b): return a.get("priority", 0) - b.get("priority", 0))

	return plan

## Updates an existing plan with new scenes or modified dependencies.
func update_plan(existing_plan: Dictionary, updates: Array) -> Dictionary:
	var new_plan := existing_plan.duplicate(true)
	var existing_scene_map := {}
	for scene in new_plan["scenes"]:
		existing_scene_map[scene["id"]] = scene

	for update in updates:
		var scene_id := update.get("id")
		if existing_scene_map.has(scene_id):
			# Merge updates into existing scene
			var existing_scene := existing_scene_map[scene_id]
			for key in update.keys():
				if key != "id":
					existing_scene[key] = update[key]
		else:
			# Add new scene
			new_plan["scenes"].append(_normalize_scene(update))

	# Re-sort by priority
	new_plan["scenes"].sort_custom(func(a, b): return a.get("priority", 0) - b.get("priority", 0))
	new_plan["metadata"]["updated_at"] = Time.get_unix_time_from_system()
	return new_plan

## Gets all dependencies for a given scene (direct and transitive).
func get_all_dependencies(plan: Dictionary, scene_id: String) -> Array:
	var all_deps := []
	var visited := []
	_add_dependencies_recursive(plan, scene_id, all_deps, visited)
	return all_deps

## Private Helpers

func _normalize_scene(scene: Dictionary) -> Dictionary:
	var normalized := {
		"id": scene.get("id", ""),
		"type": scene.get("type", "Node2D"),
		"path": scene.get("path", ""),
		"priority": scene.get("priority", 0),
		"dependencies": scene.get("dependencies", []),
		"description": scene.get("description", ""),
		"is_root": scene.get("is_root", false)
	}
	return normalized

func _add_dependencies_recursive(plan: Dictionary, scene_id: String, all_deps: Array, visited: Array):
	if visited.has(scene_id):
		return
	visited.append(scene_id)

	var scene_map := {}
	for scene in plan.get("scenes", []):
		scene_map[scene["id"]] = scene

	if not scene_map.has(scene_id):
		return

	var scene := scene_map[scene_id]
	for dep_id in scene.get("dependencies", []):
		if not all_deps.has(dep_id):
			all_deps.append(dep_id)
			_add_dependencies_recursive(plan, dep_id, all_deps, visited)