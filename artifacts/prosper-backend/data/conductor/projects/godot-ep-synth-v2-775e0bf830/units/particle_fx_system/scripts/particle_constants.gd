extends RefCounted

# Particle system constants for consistent behavior across effects
class_name ParticleConstants

# Emission rates (particles per second)
const PROJECTILE_TRAIL_EMISSION_RATE: float = 30.0
const EXPLOSION_EMISSION_RATE: float = 100.0
const PICKUP_EMISSION_RATE: float = 15.0

# Particle lifetimes (seconds)
const PROJECTILE_TRAIL_LIFETIME: float = 0.3
const EXPLOSION_LIFETIME: float = 0.8
const PICKUP_LIFETIME: float = 1.0

# Particle counts (for pooling)
const PROJECTILE_TRAIL_POOL_SIZE: int = 50
const EXPLOSION_POOL_SIZE: int = 20
const PICKUP_POOL_SIZE: int = 30

# Visual properties
const EXPLOSION_SPREAD: float = 360.0
const EXPLOSION_SPEED: float = 200.0
const EXPLOSION_GRAVITY: float = 50.0
const PROJECTILE_TRAIL_SPEED: float = 100.0

# Colors (normalized RGBA)
const COLOR_EXPLOSION: Color = Color(1.0, 0.5, 0.0, 1.0)
const COLOR_PROJECTILE_TRAIL: Color = Color(0.0, 1.0, 1.0, 0.8)
const COLOR_PICKUP: Color = Color(1.0, 1.0, 0.0, 1.0)

# Error thresholds
const MIN_GPU_PARTICLES_SUPPORT: int = 1000