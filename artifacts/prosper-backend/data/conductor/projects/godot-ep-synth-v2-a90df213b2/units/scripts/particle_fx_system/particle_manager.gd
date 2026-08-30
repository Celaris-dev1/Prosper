extends Node
class_name ParticleManager

# Central manager for all particle effects in the game
# Handles creation, pooling, and cleanup of particle emitters

signal particle_system_initialized
signal emitter_created(emitter_node: Node2D)
signal emitter_destroyed(emitter_node: Node2D)
signal performance_warning(message: String)

@onready var _active_emitters: Array[Node2D] = []
@onready var _emitter_pool: Array[Node2D] = []
@onready var _cleanup_timer: Timer = Timer.new()

const Constants := preload("res://scripts/scoring_system/constants.gd")

func _ready() -> void:
    _setup_cleanup_timer()
    emit_signal("particle_system_initialized")

func _setup_cleanup_timer() -> void:
    add_child(_cleanup_timer)
    _cleanup_timer.timeout.connect(_on_cleanup_timeout)
    _cleanup_timer.timeout.connect(_cleanup_timer.start, CONNECT_ONE_WAY)
    _cleanup_timer.start(Constants.EMITTER_CLEANUP_DELAY)

func _on_cleanup_timeout() -> void:
    _cleanup_inactive_emitters()

func _cleanup_inactive_emitters() -> void:
    var to_remove: Array[Node2D] = []
    for emitter in _active_emitters:
        if not is_instance_valid(emitter) or not emitter.is_visible_in_tree():
            to_remove.append(emitter)

    for emitter in to_remove:
        _active_emitters.erase(emitter)
        if is_instance_valid(emitter):
            emitter.queue_free()
        emit_signal("emitter_destroyed", emitter)

    if _active_emitters.size() > Constants.MAX_ACTIVE_EMITTERS:
        emit_signal("performance_warning", "Too many active emitters: %d" % _active_emitters.size())

func create_explosion(position: Vector2, scale: float = 1.0) -> Node2D:
    var explosion_scene := preload("res://scenes/effects/explosion.tscn")
    if explosion_scene == null:
        push_error("Explosion scene not found!")
        return null

    var explosion := explosion_scene.instantiate()
    if not is_instance_valid(explosion):
        push_error("Failed to instantiate explosion!")
        return null

    _configure_emitter(explosion, position, scale)
    _active_emitters.append(explosion)
    emit_signal("emitter_created", explosion)
    return explosion

func create_trail(parent: Node2D, offset: Vector2 = Vector2.ZERO) -> Node2D:
    var trail_scene := preload("res://scripts/particle_fx_system/trail.gd")
    if trail_scene == null:
        push_error("Trail script not found!")
        return null

    var trail := GPUParticles2D.new()
    trail.process_mode = Node.PROCESS_MODE_ALWAYS
    trail.emitting = true
    trail.amount = Constants.TRAIL_MAX_PARTICLES
    trail.emission_shape = GPUParticles2D.EMISSION_SHAPE_POINT
    trail.direction = Vector2.RIGHT
    trail.spread = deg_to_rad(Constants.TRAIL_SPREAD)
    trail.velocity_min = Constants.TRAIL_VELOCITY_MIN
    trail.velocity_max = Constants.TRAIL_VELOCITY_MAX
    trail.gravity = Vector2.DOWN * Constants.TRAIL_GRAVITY
    trail.lifetime = Constants.TRAIL_LIFETIME
    trail.color_ramp = _create_color_ramp(
        Constants.TRAIL_COLOR_START,
        Constants.TRAIL_COLOR_END
    )
    trail.scale_ramp = _create_scale_ramp(
        Constants.TRAIL_SCALE_START,
        Constants.TRAIL_SCALE_END
    )

    var texture := load(Constants.TEXTURE_TRAIL)
    if texture != null:
        trail.texture = texture

    parent.add_child(trail)
    trail.global_position = parent.global_position + offset
    _active_emitters.append(trail)
    emit_signal("emitter_created", trail)
    return trail

func create_pickup_effect(position: Vector2) -> Node2D:
    var pickup := GPUParticles2D.new()
    pickup.process_mode = Node.PROCESS_MODE_ALWAYS
    pickup.emitting = true
    pickup.amount = Constants.PICKUP_MAX_PARTICLES
    pickup.emission_shape = GPUParticles2D.EMISSION_SHAPE_POINT
    pickup.direction = Vector2.UP
    pickup.spread = deg_to_rad(Constants.PICKUP_SPREAD)
    pickup.velocity_min = Constants.PICKUP_VELOCITY_MIN
    pickup.velocity_max = Constants.PICKUP_VELOCITY_MAX
    pickup.gravity = Vector2.DOWN * Constants.PICKUP_GRAVITY
    pickup.lifetime = Constants.PICKUP_LIFETIME
    pickup.color_ramp = _create_color_ramp(
        Constants.PICKUP_COLOR_START,
        Constants.PICKUP_COLOR_END
    )
    pickup.scale_ramp = _create_scale_ramp(
        Constants.PICKUP_SCALE_START,
        Constants.PICKUP_SCALE_END
    )

    var texture := load(Constants.TEXTURE_PICKUP)
    if texture != null:
        pickup.texture = texture

    get_tree().root.add_child(pickup)
    pickup.global_position = position
    _active_emitters.append(pickup)
    emit_signal("emitter_created", pickup)
    return pickup

func _configure_emitter(emitter: Node2D, position: Vector2, scale: float) -> void:
    emitter.global_position = position
    emitter.scale = Vector2(scale, scale)
    if emitter is GPUParticles2D:
        var gpu_emitter := emitter as GPUParticles2D
        gpu_emitter.restart()

func _create_color_ramp(start_color: Color, end_color: Color) -> Gradient:
    var gradient := Gradient.new()
    gradient.add_color(0.0, start_color)
    gradient.add_color(1.0, end_color)
    return gradient

func _create_scale_ramp(start_scale: float, end_scale: float) -> Gradient:
    var gradient := Gradient.new()
    gradient.add_color(0.0, Vector2(start_scale, start_scale))
    gradient.add_color(1.0, Vector2(end_scale, end_scale))
    return gradient

func validate_emitter_parameters(emitter: GPUParticles2D) -> bool:
    if not is_instance_valid(emitter):
        return false

    if emitter.amount > Constants.PARTICLE_POOL_SIZE:
        push_warning("Emitter amount exceeds pool size!")
        return false

    if emitter.lifetime <= 0:
        push_warning("Emitter lifetime must be positive!")
        return false

    if emitter.velocity_max < 0:
        push_warning("Emitter velocity cannot be negative!")
        return false

    return true

func clear_all_effects() -> void:
    for emitter in _active_emitters:
        if is_instance_valid(emitter):
            emitter.queue_free()
    _active_emitters.clear()
    emit_signal("performance_warning", "All particle effects cleared")