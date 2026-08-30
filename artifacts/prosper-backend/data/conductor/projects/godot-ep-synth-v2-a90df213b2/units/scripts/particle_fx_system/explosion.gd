extends GPUParticles2D
class_name ExplosionEffect

# Explosion particle effect component
# Handles the visual representation of explosions in the game

const Constants := preload("res://scripts/scoring_system/constants.gd")

func _ready() -> void:
    _setup_explosion_parameters()
    emitting = true

func _setup_explosion_parameters() -> void:
    process_mode = PROCESS_MODE_ALWAYS
    amount = Constants.EXPLOSION_MAX_PARTICLES
    emission_shape = EMISSION_SHAPE_SPHERE
    emission_half_extents = Vector3(0.5, 0.5, 0.5)
    direction = Vector3.UP
    spread = deg_to_rad(Constants.EXPLOSION_SPREAD)
    velocity_min = Constants.EXPLOSION_VELOCITY_MIN
    velocity_max = Constants.EXPLOSION_VELOCITY_MAX
    gravity = Vector3.DOWN * Constants.EXPLOSION_GRAVITY
    lifetime = Constants.EXPLOSION_LIFETIME

    color_ramp = _create_color_ramp(
        Constants.EXPLOSION_COLOR_START,
        Constants.EXPLOSION_COLOR_END
    )

    scale_ramp = _create_scale_ramp(
        Constants.EXPLOSION_SCALE_START,
        Constants.EXPLOSION_SCALE_END
    )

    var texture := load(Constants.TEXTURE_EXPLOSION)
    if texture != null:
        self.texture = texture

    # Set emission to burst all particles at once
    emission_rate = Constants.EXPLOSION_EMIT_RATE
    pre_process = true

func _create_color_ramp(start_color: Color, end_color: Color) -> Gradient:
    var gradient := Gradient.new()
    gradient.add_color(0.0, start_color)
    gradient.add_color(0.5, Color(start_color.r, start_color.g, start_color.b, 0.5))
    gradient.add_color(1.0, end_color)
    return gradient

func _create_scale_ramp(start_scale: float, end_scale: float) -> Gradient:
    var gradient := Gradient.new()
    gradient.add_color(0.0, Vector2(start_scale, start_scale))
    gradient.add_color(0.5, Vector2(end_scale * 0.7, end_scale * 0.7))
    gradient.add_color(1.0, Vector2(end_scale, end_scale))
    return gradient

func _process(delta: float) -> void:
    # Stop emitting after first frame to create burst effect
    if emitting and frame == 1:
        emitting = false