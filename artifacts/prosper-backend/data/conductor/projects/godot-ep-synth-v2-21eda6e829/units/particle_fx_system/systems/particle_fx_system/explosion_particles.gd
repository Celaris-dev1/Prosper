extends GPUParticles2D

# Explosion particle effect
# Creates a burst of particles for explosion visuals

func _ready() -> void:
	# Configure particle emitter
	process_mode = PROCESS_MODE_LOCAL
	emitting = false
	one_shot = true
	amount = Constants.EXPLOSION_PARTICLE_COUNT
	spread = Constants.EXPLOSION_SPREAD
	gravity = Vector2.DOWN * Constants.EXPLOSION_GRAVITY

	# Initial velocity
	initial_velocity = Constants.EXPLOSION_INITIAL_VELOCITY
	velocity_random = 0.5

	# Lifetime
	lifetime = Constants.EXPLOSION_LIFETIME
	lifetime_randomness = 0.2

	# Scale
	scale = 0.5
	scale_random = 0.3

	# Color
	color = Color.RED
	color_random = Vector3(0.2, 0.2, 0.2)
	alpha = 1.0
	alpha_random = 0.1

	# Direction
	direction = Vector2.RIGHT
	spread = PI * 2

	# Emission
	emission_shape = EMISSION_SHAPE_SPHERE
	emission_half_extents = Vector3(0.5, 0.5, 0.5)

	# Start emitting
	restart()
	# Auto-destroy after lifetime
	await get_tree().create_timer(lifetime + 0.1).timeout
	queue_free()