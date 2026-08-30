extends RefCounted

# Particle FX System Constants
# Centralized configuration for all particle effects

# Emission rates (particles per second)
const EXPLOSION_EMIT_RATE := 120.0
const TRAIL_EMIT_RATE := 60.0
const PICKUP_EMIT_RATE := 40.0

# Particle lifetimes (seconds)
const EXPLOSION_LIFETIME := 0.8
const TRAIL_LIFETIME := 0.3
const PICKUP_LIFETIME := 1.2

# Particle counts (max particles per emitter)
const EXPLOSION_MAX_PARTICLES := 50
const TRAIL_MAX_PARTICLES := 20
const PICKUP_MAX_PARTICLES := 30

# Spread angles (degrees)
const EXPLOSION_SPREAD := 360.0
const TRAIL_SPREAD := 10.0
const PICKUP_SPREAD := 45.0

# Velocity ranges
const EXPLOSION_VELOCITY_MIN := 50.0
const EXPLOSION_VELOCITY_MAX := 200.0
const TRAIL_VELOCITY_MIN := 10.0
const TRAIL_VELOCITY_MAX := 30.0
const PICKUP_VELOCITY_MIN := 20.0
const PICKUP_VELOCITY_MAX := 80.0

# Gravity factors
const EXPLOSION_GRAVITY := 0.5
const TRAIL_GRAVITY := 0.0
const PICKUP_GRAVITY := 0.2

# Colors (normalized RGBA)
const EXPLOSION_COLOR_START := Color(1.0, 0.5, 0.1, 1.0)
const EXPLOSION_COLOR_END := Color(1.0, 0.2, 0.0, 0.0)
const TRAIL_COLOR_START := Color(0.0, 1.0, 1.0, 0.8)
const TRAIL_COLOR_END := Color(0.0, 0.5, 1.0, 0.0)
const PICKUP_COLOR_START := Color(0.0, 1.0, 0.0, 0.8)
const PICKUP_COLOR_END := Color(0.0, 0.5, 0.0, 0.0)

# Scale factors
const EXPLOSION_SCALE_START := 0.5
const EXPLOSION_SCALE_END := 1.5
const TRAIL_SCALE_START := 0.3
const TRAIL_SCALE_END := 0.1
const PICKUP_SCALE_START := 0.4
const PICKUP_SCALE_END := 0.8

# Texture paths (relative to project root)
const TEXTURE_EXPLOSION := "res://assets/textures/particle_explosion.png"
const TEXTURE_TRAIL := "res://assets/textures/particle_trail.png"
const TEXTURE_PICKUP := "res://assets/textures/particle_pickup.png"

# Performance thresholds
const MAX_ACTIVE_EMITTERS := 100
const EMITTER_CLEANUP_DELAY := 2.0
const PARTICLE_POOL_SIZE := 500