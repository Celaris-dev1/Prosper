extends Node

## ObstaclePool: Manages a pool of obstacle scenes for efficient instantiation.
## Preloads and reuses obstacle scenes to minimize memory overhead.

@export var ledge_scene: PackedScene
@export var piton_scene: PackedScene
@export var ice_hazard_scene: PackedScene

var _ledge_pool: Array = []
var _piton_pool: Array = []
var _ice_pool: Array = []

func initialize() -> void:
	_ledge_pool = []
	_piton_pool = []
	_ice_pool = []

## Get an obstacle instance from the pool or create a new one.
func get_obstacle(obstacle_type: String) -> Node2D:
	match obstacle_type:
		"ledge":
			if _ledge_pool.size() > 0:
				var ledge: Node2D = _ledge_pool.pop_back()
				ledge.visible = true
				return ledge
			else:
				var new_ledge: Node2D = ledge_scene.instantiate()
				return new_ledge
		"piton":
			if _piton_pool.size() > 0:
				var piton: Node2D = _piton_pool.pop_back()
				piton.visible = true
				return piton
			else:
				var new_piton: Node2D = piton_scene.instantiate()
				return new_piton
		"ice_hazard":
			if _ice_pool.size() > 0:
				var ice: Node2D = _ice_pool.pop_back()
				ice.visible = true
				return ice
			else:
				var new_ice: Node2D = ice_hazard_scene.instantiate()
				return new_ice
		_:
			push_error("Unknown obstacle type: %s" % obstacle_type)
			return null

## Return an obstacle to the pool for reuse.
func return_obstacle(obstacle: Node2D, obstacle_type: String) -> void:
	obstacle.visible = false
	match obstacle_type:
		"ledge":
			_ledge_pool.append(obstacle)
		"piton":
			_piton_pool.append(obstacle)
		"ice_hazard":
			_ice_pool.append(obstacle)
		_:
			push_error("Unknown obstacle type: %s" % obstacle_type)

## Clear all pools (e.g., on level unload).
func clear_pools() -> void:
	for ledge in _ledge_pool:
		ledge.queue_free()
	_ledge_pool.clear()

	for piton in _piton_pool:
		piton.queue_free()
	_piton_pool.clear()

	for ice in _ice_pool:
		ice.queue_free()
	_ice_pool.clear()