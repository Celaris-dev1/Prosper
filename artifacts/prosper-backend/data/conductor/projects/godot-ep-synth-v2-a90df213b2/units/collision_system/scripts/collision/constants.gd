extends RefCounted

## Collision Layer Constants
## Godot 4 uses 32 collision layers (0-31). We define explicit layers for game entities.

# Collision Layers (bit flags)
enum CollisionLayer {
	PLAYER = 1 << 0,      # Layer 1 (bit 0)
	ENEMY = 1 << 1,       # Layer 2 (bit 1)
	PROJECTILE = 1 << 2,  # Layer 3 (bit 2)
	PICKUP = 1 << 3,      # Layer 4 (bit 3)
	BOSS = 1 << 4,        # Layer 5 (bit 4)
	WALL = 1 << 5,        # Layer 6 (bit 5)
}

# Collision Masks (what each layer can collide with)
enum CollisionMask {
	PLAYER_MASK = CollisionLayer.ENEMY | CollisionLayer.PROJECTILE | CollisionLayer.PICKUP | CollisionLayer.BOSS | CollisionLayer.WALL,
	ENEMY_MASK = CollisionLayer.PLAYER | CollisionLayer.PROJECTILE | CollisionLayer.WALL,
	PROJECTILE_MASK = CollisionLayer.PLAYER | CollisionLayer.ENEMY | CollisionLayer.BOSS | CollisionLayer.WALL,
	PICKUP_MASK = CollisionLayer.PLAYER,
	BOSS_MASK = CollisionLayer.PLAYER | CollisionLayer.PROJECTILE | CollisionLayer.WALL,
	WALL_MASK = CollisionLayer.PLAYER | CollisionLayer.ENEMY | CollisionLayer.PROJECTILE | CollisionLayer.BOSS,
}

# Damage types
enum DamageType {
	KINETIC,
	ENERGY,
	EXPLOSIVE,
	PIERCING,
}

# Hit effect types
enum HitEffectType {
	NONE,
	SMALL_EXPLOSION,
	BIG_EXPLOSION,
	ELECTRIC_SPARK,
	ICE_FREEZE,
	FIRE_BURN,
}

# Default collision shape radii
const DEFAULT_PLAYER_RADIUS: float = 16.0
const DEFAULT_ENEMY_RADIUS: float = 12.0
const DEFAULT_PROJECTILE_RADIUS: float = 4.0
const DEFAULT_PICKUP_RADIUS: float = 8.0
const DEFAULT_BOSS_RADIUS: float = 32.0

# Cooldown for hit registration to prevent double-counting (in seconds)
const HIT_COOLDOWN: float = 0.1
const RAPID_COLLISION_THRESHOLD: float = 0.05  # Minimum time between collisions to register as separate