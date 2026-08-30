extends RefCounted

# Collision layer/mask constants for Godot's physics layers
# These must match the project's physics layer setup

# Layer indices (1-32)
enum CollisionLayers {
	LAYER_PLAYER = 1,
	LAYER_ENEMY = 2,
	LAYER_PROJECTILE = 4,
	LAYER_PICKUP = 8,
	LAYER_WALL = 16
}

# Mask indices (what each layer can collide with)
enum CollisionMasks {
	MASK_PLAYER = LAYER_ENEMY | LAYER_PROJECTILE | LAYER_PICKUP | LAYER_WALL,
	MASK_ENEMY = LAYER_PLAYER | LAYER_PROJECTILE | LAYER_WALL,
	MASK_PROJECTILE = LAYER_PLAYER | LAYER_ENEMY | LAYER_WALL,
	MASK_PICKUP = LAYER_PLAYER,
	MASK_WALL = LAYER_PLAYER | LAYER_ENEMY | LAYER_PROJECTILE
}

# Returns true if the layer is valid for collision checks
static func is_valid_layer(layer: int) -> bool:
	return layer == CollisionLayers.LAYER_PLAYER || \
	       layer == CollisionLayers.LAYER_ENEMY || \
	       layer == CollisionLayers.LAYER_PROJECTILE || \
	       layer == CollisionLayers.LAYER_PICKUP