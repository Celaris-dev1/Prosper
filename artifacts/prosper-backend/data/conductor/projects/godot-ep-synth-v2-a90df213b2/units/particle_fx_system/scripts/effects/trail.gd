extends GPUParticles2D

class_name TrailEffect

# Continuous trail effect for projectiles

@export var duration: float = Constants.TRAIL_DURATION
@export var emit_rate: float = Constants.TRAIL_EMIT_RATE
@export var width: float = Constants.TRAIL_WIDTH

var target_node: Node2D
var is_active := false

func _ready():
	process_mode = PROCESS_MODE_ALWAYS
	emitting = false
	amount = 1
	restart()

func start_effect(parent: Node2D):
	target_node = parent
	is_active = true
	emitting = true
	visible = true
	parent.add_child(self)
	_configure_particles()

func stop_effect():
	is_active = false
	emitting = false
	visible = false
	queue_free()

func _process(delta: float):
	if not is_active or not target_node:
		stop_effect()
		return

	global_position = target_node.global_position

func _configure_particles():
	emission_shape = EMISSION_SHAPE_POINT
	emission_half_extents = Vector3(0.0, 0.0, 0.0)
	emission_half_extents_depth = 0.0
	emission_point_velocity = 0.0
	emission_normal_velocity = 0.0
	emission_tangent_velocity = 0.0
	emission_random_velocity = 0.0
	amount = 1
	lifetime = duration
	pre_process_time = 0.0
	emit_flags = EMISSION_FLAG_EMIT_ON_START
	emission_rate = emit_rate
	spread = Vector2(width, width)
	gravity = Vector2.ZERO
	initial_velocity = 0.0
	scale = Vector3(width, width, 1.0)