extends RefCounted
## Collision layer/mask constants for the game.
## Centralized to avoid magic numbers and ensure consistency.

# Collision layers (bit flags)
const LAYER_PLAYER := 1
const LAYER_ENEMY := 2
const LAYER_PROJECTILE := 4
const LAYER_PICKUP := 8
const LAYER_BOSS := 16
const LAYER_WALL := 32

# Collision masks (what each layer can collide with)
const MASK_PLAYER := LAYER_ENEMY | LAYER_PROJECTILE | LAYER_PICKUP | LAYER_BOSS | LAYER_WALL
const MASK_ENEMY := LAYER_PLAYER | LAYER_PROJECTILE | LAYER_WALL
const MASK_PROJECTILE := LAYER_PLAYER | LAYER_ENEMY | LAYER_BOSS | LAYER_WALL
const MASK_PICKUP := LAYER_PLAYER
const MASK_BOSS := LAYER_PLAYER | LAYER_PROJECTILE | LAYER_WALL
const MASK_WALL := LAYER_PLAYER | LAYER_ENEMY | LAYER_PROJECTILE | LAYER_BOSS

# Helper to validate layer/mask setup
static func validate_layers(node: Node) -> bool:
	var area := node as Area2D
	if area == null:
		return false
	# Check if the node's collision layers/masks are set correctly
	# based on its type (determined by its groups or name)
	var expected_layer := 0
	var expected_mask := 0

	if node.is_in_group("player"):
		expected_layer = LAYER_PLAYER
		expected_mask = MASK_PLAYER
	elif node.is_in_group("enemy"):
		expected_layer = LAYER_ENEMY
		expected_mask = MASK_ENEMY
	elif node.is_in_group("projectile"):
		expected_layer = LAYER_PROJECTILE
		expected_mask = MASK_PROJECTILE
	elif node.is_in_group("pickup"):
		expected_layer = LAYER_PICKUP
		expected_mask = MASK_PICKUP
	elif node.is_in_group("boss"):
		expected_layer = LAYER_BOSS
		expected_mask = MASK_BOSS
	elif node.is_in_group("wall"):
		expected_layer = LAYER_WALL
		expected_mask = MASK_WALL
	else:
		return false # Unknown type

	return (area.collision_layer == expected_layer) and (area.collision_mask == expected_mask)