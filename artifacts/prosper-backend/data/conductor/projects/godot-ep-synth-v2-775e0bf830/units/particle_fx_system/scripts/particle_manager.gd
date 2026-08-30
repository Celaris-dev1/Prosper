extends Node
class_name ParticleManager

# Central manager for all particle effects in the game
# Handles spawning, pooling, and cleanup of particle systems

signal particles_spawned(effect_type: String, position: Vector2)
signal particles_finished(effect_type: String)

@export var explosion_scene: PackedScene
@export var projectile_trail_scene: PackedScene
@export var pickup_scene: PackedScene

@onready var pool: ParticlePool = ParticlePool.new()

var _supported: bool = true

func _ready() -> void:
	_check_gpu_support()
	_initialize_pools()

func _check_gpu_support() -> void:
	if not ProjectSettings.get("rendering/renderer/rendering_method") == "forward_plus":
		push_warning("ParticleManager: GPUParticles2D may not be fully supported with current rendering method")
	_supported = false
	return

	var max_particles = ProjectSettings.get("rendering/limits/particles/max_particles")
	if max_particles < ParticleConstants.MIN_GPU_PARTICLES_SUPPORT:
		push_warning("ParticleManager: GPU particle support insufficient (max: %d, required: %d)" % [max_particles, ParticleConstants.MIN_GPU_PARTICLES_SUPPORT])
		_supported = false

func _initialize_pools() -> void:
	if not _supported:
		return

	pool.initialize_pool("explosion", explosion_scene, ParticleConstants.EXPLOSION_POOL_SIZE)
	pool.initialize_pool("projectile_trail", projectile_trail_scene, ParticleConstants.PROJECTILE_TRAIL_POOL_SIZE)
	pool.initialize_pool("pickup", pickup_scene, ParticleConstants.PICKUP_POOL_SIZE)

func spawn_explosion(position: Vector2, scale: float = 1.0) -> GPUParticles2D:
	if not _supported:
		return null

	var particles = pool.get_particles("explosion")
	if particles == null:
		return null

	_add_to_scene(particles, position)
	particles.emitting = true
	particles.amount = ParticleConstants.EXPLOSION_EMISSION_RATE
	particles.lifetime = ParticleConstants.EXPLOSION_LIFETIME
	particles.scale = Vector2(scale, scale)
	particles.modulate = ParticleConstants.COLOR_EXPLOSION

	particles_spawned.emit("explosion", position)
	return particles

func spawn_projectile_trail(position: Vector2, direction: Vector2) -> GPUParticles2D:
	if not _supported:
		return null

	var particles = pool.get_particles("projectile_trail")
	if particles == null:
		return null

	_add_to_scene(particles, position)
	particles.emitting = true
	particles.amount = ParticleConstants.PROJECTILE_TRAIL_EMISSION_RATE
	particles.lifetime = ParticleConstants.PROJECTILE_TRAIL_LIFETIME
	particles.direction = direction
	particles.modulate = ParticleConstants.COLOR_PROJECTILE_TRAIL

	particles_spawned.emit("projectile_trail", position)
	return particles

func spawn_pickup_effect(position: Vector2) -> GPUParticles2D:
	if not _supported:
		return null

	var particles = pool.get_particles("pickup")
	if particles == null:
		return null

	_add_to_scene(particles, position)
	particles.emitting = true
	particles.amount = ParticleConstants.PICKUP_EMISSION_RATE
	particles.lifetime = ParticleConstants.PICKUP_LIFETIME
	particles.modulate = ParticleConstants.COLOR_PICKUP

	particles_spawned.emit("pickup", position)
	return particles

func _add_to_scene(particles: GPUParticles2D, position: Vector2) -> void:
	particles.global_position = position
	add_child(particles)
	particles.connect("finished", _on_particles_finished.bind(particles))

func _on_particles_finished(particles: GPUParticles2D) -> void:
	particles_finished.emit(particles.name)
	pool.return_particles(particles.name, particles)

func cleanup() -> void:
	pool.clear_all()