extends GPUParticles2D

class_name ExplosionParticles

# Explosion particle effect
# Creates a burst of particles for explosion visuals

@export var particle_count: int = Constants.EXPLOSION_PARTICLE_COUNT
@export var particle_lifetime: float = Constants.EXPLOSION_PARTICLE_LIFETIME
@export var particle_spread: float = Constants.EXPLOSION_PARTICLE_SPREAD
@export var particle_gravity: float = Constants.EXPLOSION_PARTICLE_GRAVITY
@export var initial_velocity: float = Constants.EXPLOSION_PARTICLE_INITIAL_VELOCITY
@export var start_color: Color = Constants.EXPLOSION_PARTICLE_COLOR
@export var end_color: Color = Constants.EXPLOSION_PARTICLE_COLOR_END

func _ready() -> void:
	_configure_emitter()

func _configure_emitter() -> void:
	"Configure the particle emitter with explosion-specific settings"
	amount = particle_count
	lifetime = particle_lifetime
	emission_shape = GPUParticles2D.EMISSION_SHAPE_SPHERE
	spread = particle_spread
	gravity = Vector2.DOWN * particle_gravity

	# Direction settings
	direction = Vector2.ZERO
	initial_velocity = initial_velocity

	# Color settings
	color_ramp.append(0.0, start_color)
	color_ramp.append(1.0, end_color)

	# Size settings
	scale = 0.5
	scale_random = 0.2

	# Acceleration settings
	acceleration = Vector2.ZERO
	acceleration_random = 0.1

	# Rotation settings
	rotation = 0.0
	rotation_random = true
	rotation_random_range = PI

	# Ensure emitter is properly configured
	if not ParticleManager.validate_emitter_settings(self):
		queue_free()