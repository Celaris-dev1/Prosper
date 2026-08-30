extends RefCounted
class_name ParticlePool

# Generic particle pool for GPUParticles2D
# Reduces instantiation overhead by reusing particle systems

signal pool_exhausted(pool_name: String)

var pools: Dictionary = {}

func _init() -> void:
	pools = {}

func initialize_pool(pool_name: String, scene: PackedScene, size: int) -> void:
	if pools.has(pool_name):
		return

	pools[pool_name] = []
	for _i in range(size):
		var instance = scene.instantiate()
		instance.finish()
		pools[pool_name].append(instance)

func get_particles(pool_name: String) -> GPUParticles2D:
	if not pools.has(pool_name):
		push_warning("ParticlePool: Requested pool '%s' does not exist" % pool_name)
		return null

	if pools[pool_name].size() == 0:
		pool_exhausted.emit(pool_name)
		return null

	var particles = pools[pool_name].pop_back()
	particles.restart()
	return particles

func return_particles(pool_name: String, particles: GPUParticles2D) -> void:
	if not pools.has(pool_name):
		push_warning("ParticlePool: Cannot return to non-existent pool '%s'" % pool_name)
		particles.queue_free()
		return

	particles.finish()
	pools[pool_name].append(particles)

func clear_pool(pool_name: String) -> void:
	if pools.has(pool_name):
		for particle in pools[pool_name]:
			particle.queue_free()
		pools.erase(pool_name)

func clear_all() -> void:
	for pool_name in pools.keys():
		clear_pool(pool_name)
	pools.clear()