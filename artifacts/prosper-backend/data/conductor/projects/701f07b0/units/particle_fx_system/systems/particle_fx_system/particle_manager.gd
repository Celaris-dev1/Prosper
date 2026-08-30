extends Node

class_name ParticleManager

# Manages particle effect emitters and their lifecycle
# Handles creation, reuse, and cleanup of particle systems

signal particle_emitter_created(emitter: GPUParticles2D)
signal particle_emitter_recycled(emitter: GPUParticles2D)
signal particle_system_error(error_msg: String)

@export var max_emitters: int = Constants.MAX_PARTICLE_EMITTERS
var _emitter_pool: Array[GPUParticles2D] = []
var _active_emitters: Array[GPUParticles2D] = []
var _recycle_queue: Array[GPUParticles2D] = []
var _recycle_timer: float = 0.0

# Preloaded scenes for particle effects
@export var explosion_scene: PackedScene
@export var projectile_trail_scene: PackedScene

func _ready() -> void:
	# Initialize the emitter pool
	_prewarm_pool()

func _process(delta: float) -> void:
	_recycle_timer += delta
	if _recycle_timer >= Constants.PARTICLE_EMITTER_REUSE_TIMEOUT:
		_recycle_timer = 0.0
		_process_recycle_queue()

func _prewarm_pool() -> void:
	"Pre-warm the particle emitter pool to avoid runtime instantiation delays"
	for i in range(max_emitters / 2):
		var emitter := _create_emitter(explosion_scene)
		_emitter_pool.append(emitter)
		emitter.finish()
		emitter.visible = false

func _create_emitter(scene: PackedScene) -> GPUParticles2D:
	"Create a new particle emitter from a scene"
	if scene == null:
		particle_system_error.emit("Cannot create emitter: scene is null")
		return null

	var emitter := scene.instantiate()
	if emitter is not GPUParticles2D:
		particle_system_error.emit("Invalid emitter scene: does not contain GPUParticles2D")
		return null

	emitter.finish()
	emitter.visible = false
	return emitter

func get_emitter(scene: PackedScene) -> GPUParticles2D:
	"Get a particle emitter from the pool or create a new one"
	if scene == null:
		particle_system_error.emit("Cannot get emitter: scene is null")
		return null

	var emitter: GPUParticles2D

	# Try to get from pool first
	if _emitter_pool.size() > 0:
		emitter = _emitter_pool.pop_back()
	else:
		# Try to recycle from queue
		if _recycle_queue.size() > 0:
			emitter = _recycle_queue.pop_back()
		else:
			# Create new emitter
			emitter = _create_emitter(scene)
			if emitter == null:
				return null

	# Reset emitter state
	emitter.reset()
	emitter.visible = true
	_active_emitters.append(emitter)
	particle_emitter_created.emit(emitter)
	return emitter

func return_emitter(emitter: GPUParticles2D) -> void:
	"Return a particle emitter to the pool for reuse"
	if emitter == null:
		return

	if emitter in _active_emitters:
		_active_emitters.erase(emitter)

	# Add to recycle queue for delayed reuse
	_recycle_queue.append(emitter)
	emitter.finish()
	emitter.visible = false
	particle_emitter_recycled.emit(emitter)

func _process_recycle_queue() -> void:
	"Process the recycle queue and move emitters back to the pool"
	while _recycle_queue.size() > 0:
		var emitter := _recycle_queue.pop_front()
		_emitter_pool.append(emitter)

func cleanup_all_emitters() -> void:
	"Clean up all active particle emitters"
	for emitter in _active_emitters:
		emitter.queue_free()
	_active_emitters.clear()
	_emitter_pool.clear()
	_recycle_queue.clear()

func validate_emitter_settings(emitter: GPUParticles2D) -> bool:
	"Validate particle emitter settings against safety thresholds"
	if emitter == null:
		return false

	# Check particle count
	if emitter.amount < Constants.MIN_PARTICLE_COUNT or emitter.amount > Constants.MAX_PARTICLE_COUNT:
		particle_system_error.emit("Invalid particle count: %d" % emitter.amount)
		return false

	# Check lifetime
	if emitter.lifetime < Constants.MIN_PARTICLE_LIFETIME or emitter.lifetime > Constants.MAX_PARTICLE_LIFETIME:
		particle_system_error.emit("Invalid particle lifetime: %f" % emitter.lifetime)
		return false

	return true