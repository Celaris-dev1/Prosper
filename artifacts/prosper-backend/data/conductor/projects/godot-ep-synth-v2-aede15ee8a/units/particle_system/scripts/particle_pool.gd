extends Node

## Object pool for particle emitters to improve performance
class_name ParticlePool

signal particle_requested(type: String)
signal particle_returned(emitter: GPUParticles3D)

@export var max_pool_size: int = 20
@export var initial_pool_size: int = 5

var _available_particles: Array[GPUParticles3D] = []
var _active_particles: Array[GPUParticles3D] = []

func _ready():
	_prewarm_pool()

func _prewarm_pool():
	for i in range(initial_pool_size):
		var particle = _create_particle("explosion")
		_available_particles.append(particle)

func _create_particle(type: String) -> GPUParticles3D:
	var particle = GPUParticles3D.new()
	particle.process_mode = GPUParticles3D.PROCESS_MODE_CPU
	particle.emitting = false
	particle.amount = 0
	particle.visible = false
	add_child(particle)
	return particle

func acquire_particle(type: String) -> GPUParticles3D:
	if _available_particles.size() > 0:
		var particle = _available_particles.pop_back()
		_active_particles.append(particle)
		return particle
	elif _active_particles.size() + _available_particles.size() < max_pool_size:
		var particle = _create_particle(type)
		_active_particles.append(particle)
		return particle
	else:
		# Pool exhausted, request new particle (handled by manager)
		emit_signal("particle_requested", type)
		return null

func release_particle(particle: GPUParticles3D):
	if _active_particles.has(particle):
		_active_particles.erase(particle)
		particle.emitting = false
		particle.visible = false
		particle.amount = 0
		_available_particles.append(particle)
		emit_signal("particle_returned", particle)

func clear_pool():
	for particle in _active_particles:
		particle.queue_free()
	for particle in _available_particles:
		particle.queue_free()
	_active_particles.clear()
	_available_particles.clear()