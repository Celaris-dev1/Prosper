extends RefCounted

# Particle FX System Constants
# Centralized configuration for particle effects

# Explosion particle settings
const EXPLOSION_PARTICLE_SCENE: String = "res://systems/particle_fx_system/explosion_particles.tscn"
const EXPLOSION_LIFETIME: float = 1.0
const EXPLOSION_PARTICLE_COUNT: int = 20
const EXPLOSION_SPREAD: float = 2.0
const EXPLOSION_GRAVITY: float = 0.5
const EXPLOSION_INITIAL_VELOCITY: float = 5.0

# Projectile trail settings
const PROJECTILE_TRAIL_SCENE: String = "res://systems/particle_fx_system/projectile_trail.tscn"
const TRAIL_LIFETIME: float = 0.5
const TRAIL_PARTICLE_COUNT: int = 5
const TRAIL_EMISSION_RATE: float = 20.0
const TRAIL_WIDTH: float = 0.2

# Particle manager settings
const MAX_ACTIVE_PARTICLES: int = 100
const PARTICLE_POOL_SIZE: int = 50
const CLEANUP_INTERVAL: float = 5.0

# Error codes
enum ParticleError {
	ERROR_NONE,
	ERROR_MISSING_RESOURCE,
	ERROR_INVALID_PARAMETER,
	ERROR_EMITTER_FAILED,
	ERROR_POOL_EXHAUSTED
}