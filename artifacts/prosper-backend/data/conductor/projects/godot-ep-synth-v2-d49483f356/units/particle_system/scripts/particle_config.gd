extends RefCounted

## Particle configuration data class.
## Immutable after construction; validated on init.

@export_class
class_name ParticleConfig

const DEFAULT_LIFETIME := 1.0
const DEFAULT_EMISSION_RATE := 30.0
const DEFAULT_GRAVITY := Vector3.DOWN * 9.8
const DEFAULT_DIRECTION := Vector3.UP
const DEFAULT_SPREAD := PI / 4
const DEFAULT_VELOCITY := 10.0
const DEFAULT_SCALE := 1.0
const DEFAULT_COLOR := Color.WHITE
const DEFAULT_TEXTURE_PATH := "res://assets/particles/particle.png"

var lifetime: float
var emission_rate: float
var gravity: Vector3
var direction: Vector3
var spread: float
var velocity: float
var scale: float
var color: Color
var texture_path: String
var is_3d: bool := false

func _init(
    p_lifetime: float = DEFAULT_LIFETIME,
    p_emission_rate: float = DEFAULT_EMISSION_RATE,
    p_gravity: Vector3 = DEFAULT_GRAVITY,
    p_direction: Vector3 = DEFAULT_DIRECTION,
    p_spread: float = DEFAULT_SPREAD,
    p_velocity: float = DEFAULT_VELOCITY,
    p_scale: float = DEFAULT_SCALE,
    p_color: Color = DEFAULT_COLOR,
    p_texture_path: String = DEFAULT_TEXTURE_PATH,
    p_is_3d: bool = false,
) -> void:
    lifetime = max(p_lifetime, 0.001)
    emission_rate = max(p_emission_rate, 0.0)
    gravity = p_gravity
    direction = p_direction.normalized()
    spread = clamp(p_spread, 0.0, PI)
    velocity = max(p_velocity, 0.0)
    scale = max(p_scale, 0.001)
    color = p_color
    texture_path = p_texture_path
    is_3d = p_is_3d
    _validate()

func _validate() -> void:
    if texture_path.is_empty():
        texture_path = DEFAULT_TEXTURE_PATH
    if not ResourceLoader.exists(texture_path):
        push_error("Particle texture not found: %s. Falling back to default." % texture_path)
        texture_path = DEFAULT_TEXTURE_PATH

func to_dict() -> Dictionary:
    return {
        "lifetime": lifetime,
        "emission_rate": emission_rate,
        "gravity": gravity,
        "direction": direction,
        "spread": spread,
        "velocity": velocity,
        "scale": scale,
        "color": color,
        "texture_path": texture_path,
        "is_3d": is_3d,
    }