extends Node

## Object pool for GPUParticles instances to reduce instantiation overhead.
## Pre-allocates a fixed number of emitters and reuses them.

const ParticleConfig = preload("res://scripts/particle_system/particle_config.gd")
signal pool_exhausted
signal emitter_acquired(emitter: GPUParticles)
signal emitter_released(emitter: GPUParticles)

@export var initial_size: int = 32
@export var max_size: int = 128

var _available: Array[GPUParticles] = []
var _in_use: Array[GPUParticles] = []

func _ready() -> void:
    _preallocate()

func _preallocate() -> void:
    for _i in range(initial_size):
        var emitter := _create_emitter()
        _available.append(emitter)

func _create_emitter() -> GPUParticles:
    var emitter := GPUParticles3D.new() if get_tree().root.get_viewport().size.z > 0 else GPUParticles2D.new()
    emitter.process_mode = Node.PROCESS_MODE_ALWAYS
    emitter.visible = false
    add_child(emitter)
    return emitter

func acquire(config: ParticleConfig) -> GPUParticles:
    var emitter: GPUParticles
    if _available.size() > 0:
        emitter = _available.pop_back()
    else:
        if _in_use.size() >= max_size:
            pool_exhausted.emit()
            return null
        emitter = _create_emitter()
    _in_use.append(emitter)
    _configure_emitter(emitter, config)
    emitter.visible = true
    emitter.restart()
    emitter_acquired.emit(emitter)
    return emitter

func release(emitter: GPUParticles) -> void:
    var idx := _in_use.find(emitter)
    if idx == -1:
        push_error("Attempted to release emitter not in pool.")
        return
    _in_use.remove_at(idx)
    emitter.visible = false
    emitter.finish()
    _available.append(emitter)
    emitter_released.emit(emitter)

func _configure_emitter(emitter: GPUParticles, config: ParticleConfig) -> void:
    if config.is_3d:
        if not emitter is GPUParticles3D:
            push_error("Config is 3D but emitter is 2D.")
            return
        var emitter_3d := emitter as GPUParticles3D
        emitter_3d.emission_box_extents = Vector3(0.1, 0.1, 0.1)
        emitter_3d.gravity = config.gravity
    else:
        if not emitter is GPUParticles2D:
            push_error("Config is 2D but emitter is 3D.")
            return
    emitter.amount = int(config.emission_rate)
    emitter.lifetime = config.lifetime
    emitter.direction = config.direction
    emitter.spread = config.spread
    emitter.initial_velocity = config.velocity
    emitter.scale = config.scale
    emitter.color = config.color
    if ResourceLoader.exists(config.texture_path):
        var texture := load(config.texture_path)
        if texture:
            emitter.texture = texture

func clear() -> void:
    for e in _in_use:
        e.queue_free()
    for e in _available:
        e.queue_free()
    _in_use.clear()
    _available.clear()
    _preallocate()