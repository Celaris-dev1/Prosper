extends Node
## EntityManager: spawns and tracks dynamic entities (bats, spike pits, gems).
## Validates spawn positions, removes out-of-bounds entities, and prevents ID duplication.

const BAT_SCENE := preload("res://scenes/entities/bat.tscn")
const SPIKE_PIT_SCENE := preload("res://scenes/entities/spike_pit.tscn")
const GEM_SCENE := preload("res://scenes/entities/gem.tscn")

## World bounds (should match level dimensions). Entities outside are removed.
@export var world_bounds := Rect2(0, 0, 1280, 720)

## Maximum number of entities to prevent abuse.
@export var max_entities := 200

## Dictionary of spawned entities keyed by unique ID.
var _entities := {}
var _next_id := 1

## Spawn a bat at the given position.
## Returns the entity ID or -1 if spawn fails.
func spawn_bat(pos: Vector2) -> int:
	return _spawn_entity(BAT_SCENE, pos, "bat")

## Spawn a spike pit at the given position.
## Returns the entity ID or -1 if spawn fails.
func spawn_spike_pit(pos: Vector2) -> int:
	return _spawn_entity(SPIKE_PIT_SCENE, pos, "spike_pit")

## Spawn a gem at the given position.
## Returns the entity ID or -1 if spawn fails.
func spawn_gem(pos: Vector2) -> int:
	return _spawn_entity(GEM_SCENE, pos, "gem")

## Remove an entity by ID. Returns true if removed.
func remove_entity(id: int) -> bool:
	if not _entities.has(id):
		return false
	var node = _entities[id].node
	if is_instance_valid(node):
		node.queue_free()
	_entities.erase(id)
	return true

## Get the node for an entity ID, or null if invalid.
func get_entity(id: int) -> Node:
	if _entities.has(id):
		return _entities[id].node
	return null

## Called every frame to clean up out-of-bounds entities.
func _process(_delta: float) -> void:
	for id in _entities.keys():
		var entry = _entities[id]
		var node = entry.node
		if not is_instance_valid(node):
			_entities.erase(id)
			continue
		if not world_bounds.has_point(node.global_position):
			remove_entity(id)

func _spawn_entity(scene: PackedScene, pos: Vector2, type: String) -> int:
	if _entities.size() >= max_entities:
		push_warning("EntityManager: max entities reached")
		return -1
	if not world_bounds.has_point(pos):
		push_warning("EntityManager: spawn position out of bounds: ", pos)
		return -1
	var node = scene.instantiate()
	node.global_position = pos
	add_child(node)
	var id = _next_id
	_next_id += 1
	_entities[id] = {
		"node": node,
		"type": type,
		"position": pos
	}
	# Connect gem collection signal if applicable
	if type == "gem" and node is Area2D:
		node.body_entered.connect(_on_gem_collected.bind(id))
	return id

func _on_gem_collected(body: Node, id: int) -> void:
	# Only collect if the body is the player (CharacterBody2D with a specific group)
	if body.is_in_group("player"):
		remove_entity(id)
		# Emit a signal for score (could be handled by a higher-level system)
		gem_collected.emit(id)

signal gem_collected(id: int)