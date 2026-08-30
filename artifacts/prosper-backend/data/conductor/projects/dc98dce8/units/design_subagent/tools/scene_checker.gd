extends RefCounted

## SceneChecker: Validates Godot scenes for proper structure and design consistency.
## Checks node hierarchies, collision shapes, and animation timings.

@export var sprite_size_tolerance: float = 0.1
@export var collision_margin: float = 0.05
@export var animation_fps_tolerance: float = 1.0

const REQUIRED_NODE_TYPES = [
	"CharacterBody2D",  # Player
	"Area2D",            # Coins, spikes
	"StaticBody2D",      # Platforms
	"TileMap",           # Level geometry
	"AnimationPlayer"   # Animations
]

const EXPECTED_ANIMATION_FPS = {
	"player": 30.0,
	"coin": 24.0,
	"spike": 24.0,
	"portal": 30.0
}

func validate_all_scenes() -> Array:
	var scenes_report = []
	var project_path = ProjectSettings.get_resource_path()

	# Find all .tscn files in the project
	var dir = DirAccess.open(project_path)
	if dir:
		_scan_scenes(dir, scenes_report)
		dir.close()

	return scenes_report

func validate_scene(scene_path: String) -> Dictionary:
	var result = {
		"path": scene_path,
		"valid": true,
		"errors": [],
		"warnings": [],
		"nodes": [],
		"animations": []
	}

	# Check if scene exists
	if not ResourceLoader.exists(scene_path):
		result["valid"] = false
		result["errors"].append({
			"type": "missing_scene",
			"message": "Scene file does not exist",
			"severity": "high"
		})
		return result

	# Load the scene
	var packed_scene = load(scene_path)
	if packed_scene == null:
		result["valid"] = false
		result["errors"].append({
			"type": "load_error",
			"message": "Failed to load scene",
			"severity": "high"
		})
		return result

	# Instantiate and validate
	var scene_root = packed_scene.instantiate()
	if scene_root == null:
		result["valid"] = false
		result["errors"].append({
			"type": "instantiation_error",
			"message": "Failed to instantiate scene",
			"severity": "high"
		})
		return result

	# Add to current scene tree temporarily for validation
	get_tree().root.add_child(scene_root)
	_validate_node_tree(scene_root, result)
	get_tree().root.remove_child(scene_root)
	scene_root.queue_free()

	return result

func _scan_scenes(dir: DirAccess, report: Array) -> void:
	dir.list_dir_begin()
	var file_name = dir.get_next()
	while file_name != "":
		if dir.current_is_dir():
			if file_name != "." and file_name != "..":
				var subdir_path = dir.get_current_dir().path_join(file_name)
				var subdir = DirAccess.open(subdir_path)
				if subdir:
					_scan_scenes(subdir, report)
					subdir.close()
		else:
			if file_name.ends_with(".tscn"):
				var full_path = dir.get_current_dir().path_join(file_name)
				report.append(validate_scene(full_path))
		file_name = dir.get_next()
	dir.list_dir_end()

func _validate_node_tree(node: Node, result: Dictionary) -> void:
	# Record node info
	var node_info = {
		"name": node.name,
		"type": node.get_class(),
		"children": []
	}
	result["nodes"].append(node_info)

	# Check for required node types
	if REQUIRED_NODE_TYPES.has(node.get_class()):
		_validate_required_node(node, result)

	# Check collision shapes
	if node is CollisionObject2D:
		_validate_collision_shapes(node, result)

	# Check animation players
	if node is AnimationPlayer:
		_validate_animations(node, result)

	# Recursively validate children
	for child in node.get_children():
		_validate_node_tree(child, result)
		node_info["children"].append(child.name)

func _validate_required_node(node: Node, result: Dictionary) -> void:
	# Check for collision shapes in physics objects
	if node is CollisionObject2D:
		var has_shape = false
		for child in node.get_children():
			if child is CollisionShape2D or child is Area2D:
				has_shape = true
				break
		if not has_shape:
			result["valid"] = false
			result["errors"].append({
				"type": "missing_collision",
				"message": "%s '%s' has no collision shape" % [node.get_class(), node.name],
				"severity": "high"
			})

func _validate_collision_shapes(node: CollisionObject2D, result: Dictionary) -> void:
	for child in node.get_children():
		if child is CollisionShape2D:
			var shape = child.shape
			if shape == null:
				result["warnings"].append({
					"type": "empty_collision",
					"message": "CollisionShape2D '%s' has no shape assigned" % child.name,
					"severity": "medium"
				})
				continue

			# Check shape size against sprite if available
			var sprite = _find_sprite_node(node)
			if sprite != null and sprite is Sprite2D:
				var sprite_size = sprite.texture.get_size()
				var shape_aabb = shape.get_aabb()
				var shape_size = shape_aabb.size

				# Calculate size difference
				var size_diff = (shape_size - sprite_size).length()
				var tolerance = sprite_size.length() * collision_margin

				if size_diff > tolerance:
					result["warnings"].append({
						"type": "collision_size_mismatch",
						"message": "Collision shape size %s doesn't match sprite size %s for '%s'" % [
							shape_size, sprite_size, node.name
						],
						"severity": "low"
					})

func _validate_animations(node: AnimationPlayer, result: Dictionary) -> void:
	for anim_name in node.get_animation_list():
		var anim = node.get_animation(anim_name)
		var expected_fps = _get_expected_fps(node.get_parent().name)
		if expected_fps != null:
			var actual_fps = 1.0 / anim.step if anim.step > 0 else 0
			if abs(actual_fps - expected_fps) > animation_fps_tolerance:
				result["warnings"].append({
					"type": "animation_fps_mismatch",
					"message": "Animation '%s' has FPS %.1f, expected %.1f (tolerance: ±%.1f)" % [
						anim_name, actual_fps, expected_fps, animation_fps_tolerance
					],
					"severity": "low"
				})

		result["animations"].append({
			"name": anim_name,
			"length": anim.length,
			"step": anim.step,
			"fps": 1.0 / anim.step if anim.step > 0 else 0
		})

func _find_sprite_node(node: Node) -> Node:
	for child in node.get_children():
		if child is Sprite2D:
			return child
		var found = _find_sprite_node(child)
		if found != null:
			return found
	return null

func _get_expected_fps(node_name: String) -> float:
	node_name = node_name.to_lower()
	for key in EXPECTED_ANIMATION_FPS:
		if key in node_name:
			return EXPECTED_ANIMATION_FPS[key]
	return null