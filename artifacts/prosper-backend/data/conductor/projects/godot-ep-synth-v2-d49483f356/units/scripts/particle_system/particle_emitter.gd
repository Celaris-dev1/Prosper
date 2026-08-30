extends Node

## Single particle emitter wrapper. Manages lifetime and auto-release to pool.

const ParticleConfig = preload("res://scripts/particle_system/particle_config.gd")
signal emitter_finished

@export var config: ParticleConfig
@export var auto_release: bool = true

var _emitter: GPUParticles
var _pool: ParticlePool
var _timer: Timer

func _ready() -> void:
    _pool = get_parent().get_node_or_null("ParticlePool")
    if not _pool:
        push_error("ParticleEmitter must be child of a node containing ParticlePool.")
        return
    _emitter = _pool.acquire(config)
    if not _emitter:
        push_error("Failed to acquire emitter from pool.")
        return
    add_child(_emitter)
    _emitter.global_position = global_position
    _setup_timer()

func _setup_timer() -> void:
    _timer = Timer.new()
    add_child(_timer)
    _timer.timeout.connect(_on_timeout)
    _timer.timeout = config.lifetime
    _timer.start()

func _on_timeout() -> void:
    if auto_release:
        _release()
    emitter_finished.emit()

func _release() -> void:
    if _emitter:
        _pool.release(_emitter)
        _emitter = null
    _timer.queue_free()

func restart() -> void:
    if _emitter:
        _emitter.restart()
    if _timer:
        _timer.start()