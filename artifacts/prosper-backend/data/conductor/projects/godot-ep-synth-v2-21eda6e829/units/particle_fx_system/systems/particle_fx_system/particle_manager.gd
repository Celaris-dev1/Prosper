extends Node
class_name ParticleManager

# Manages particle effects across the game
# Handles creation, pooling, and cleanup of particle emitters

signal particle_created(emitter: Node2D)
signal particle_destroyed(emitter: Node2D)
signal error_occurred(error: int, message: String)

@onready var explosion_scene: PackedScene = preload(Constants.EXPLOSION_PARTICLE_SCENE)
@onready var trail_scene: PackedScene = preload(Constants.PROJECTILE_TRAIL_SCENE)

var active_particles: Array[Node2D] = []
var particle_pool: Array[Node2D] = []
var cleanup_timer: float = 0.0

func _ready() -> void:
	# Pre-warm the particle pool
	_prewarm_pool()
	# Set up cleanup timer
	cleanup_timer = Constants.CLEANUP_INTERVAL

func _process(delta: float) -> void:
	cleanup_timer -= delta
	if cleanup_timer <= 0.0:
		_cleanup_inactive_particles()
		cleanup_timer = Constants.CLEANUP_INTERVAL

func _prewarm_pool() -> void:
	for _i in range(Constants.PARTICLE_POOL_SIZE):
		var explosion: Node2D = _create_explosion()
		particle_pool.append(explosion)
		explosion.queue_free()

func create_explosion(position: Vector2, scale: Vector2 = Vector2(1, 1)) -> Node2D:
	var emitter: Node2D
	if particle_pool.size() > 0:
		emitter = particle_pool.pop_back()
		emitter.position = position
		emitter.scale = scale
		emitter.show()
	else:
		if explosion_scene == null:
			_error_occurred(Constants.ParticleError.ERROR_MISSING_RESOURCE, "Explosion particle scene not loaded")
			return null
		emitter = explosion_scene.instantiate()
		emitter.position = position
		emitter.scale = scale
		add_child(emitter)

	active_particles.append(emitter)
	emitter.timeout.connect(_on_particle_finished.bind(emitter))
	particle_created.emit(emitter)
	return emitter

func create_projectile_trail(parent: Node2D, position: Vector2) -> Node2D:
	var emitter: Node2D
	if trail_scene == null:
		_error_occurred(Constants.ParticleError.ERROR_MISSING_RESOURCE, "Projectile trail scene not loaded")
		return null

	emitter = trail_scene.instantiate()
	emitter.position = position
	parent.add_child(emitter)
	active_particles.append(emitter)
	particle_created.emit(emitter)
	return emitter

func _on_particle_finished(emitter: Node2D) -> void:
	emitter.hide()
	active_particles.erase(emitter)
	particle_pool.append(emitter)
	particle_destroyed.emit(emitter)

func _cleanup_inactive_particles() -> void:
	var to_remove: Array[Node2D] = []
	for emitter in active_particles:
		if not emitter.is_visible():
			to_remove.append(emitter)

	for emitter in to_remove:
		active_particles.erase(emitter)
		emitter.queue_free()

func _error_occurred(error: int, message: String) -> void:
	error_occurred.emit(error, message)
	push_error(message)

func validate_emitter(emitter: Node2D) -> bool:
	if emitter == null:
		return false
	if not emitter is GPUParticles2D:
		_error_occurred(Constants.ParticleError.ERROR_INVALID_PARAMETER, "Invalid emitter type")
		return false
	return true