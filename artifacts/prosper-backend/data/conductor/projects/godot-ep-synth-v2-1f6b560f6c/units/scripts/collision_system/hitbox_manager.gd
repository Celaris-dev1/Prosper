extends RefCounted
## Manages hitbox cooldowns and collision validation for entities.
## Prevents rapid repeated collisions (e.g., bullet spamming through enemies).

const CollisionLayers := preload("res://scripts/collision_system/collision_layers.gd")

# Cooldown time in seconds for hitboxes after a collision
const DEFAULT_HITBOX_COOLDOWN := 0.1

var hitbox_cooldowns: Dictionary = {}

## Register a hitbox for an entity. Must be called when the entity is initialized.
func register_hitbox(entity: Node, cooldown: float = DEFAULT_HITBOX_COOLDOWN) -> void:
	if entity == null:
		return
	hitbox_cooldowns[entity.get_instance_id()] = {
		"entity": entity,
		"cooldown": cooldown,
		"last_hit_time": 0.0
	}

## Check if an entity's hitbox is on cooldown.
func is_on_cooldown(entity: Node) -> bool:
	var instance_id := entity.get_instance_id()
	if not hitbox_cooldowns.has(instance_id):
		return false
	var data := hitbox_cooldowns[instance_id]
	return Time.get_ticks_msec() - data["last_hit_time"] < data["cooldown"] * 1000

## Mark an entity's hitbox as hit (starts cooldown).
func mark_hit(entity: Node) -> void:
	var instance_id := entity.get_instance_id()
	if hitbox_cooldowns.has(instance_id):
		hitbox_cooldowns[instance_id]["last_hit_time"] = Time.get_ticks_msec()

## Unregister a hitbox (e.g., when entity is freed).
func unregister_hitbox(entity: Node) -> void:
	var instance_id := entity.get_instance_id()
	if hitbox_cooldowns.has(instance_id):
		hitbox_cooldowns.erase(instance_id)

## Validate that a collision is allowed (not on cooldown and layers/masks are correct).
func validate_collision(entity_a: Node, entity_b: Node) -> bool:
	if entity_a == null or entity_b == null:
		return false
	# Check cooldowns
	if is_on_cooldown(entity_a) or is_on_cooldown(entity_b):
		return false
	# Check layer/mask setup
	if not CollisionLayers.validate_layers(entity_a) or not CollisionLayers.validate_layers(entity_b):
		return false
	return true