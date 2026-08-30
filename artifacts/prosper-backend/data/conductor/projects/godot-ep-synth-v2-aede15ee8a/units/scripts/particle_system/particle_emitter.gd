extends GPUParticles3D

## Individual particle emitter with configuration and lifecycle management
class_name ParticleEmitter

const ParticleConfig = preload("res://scripts/particle_system/particle_config.gd")
signal emitter_finished
signal configuration_error(error: String)

@export var config: Dictionary = ParticleConfig.DEFAULT_EXPLOSION
@export var auto_release: bool = true

var _original_config: Dictionary
var _active: bool = false

func _ready():
	_original_config = config.duplicate()
	_apply_config()
	_set_process(false)

func _apply_config():
	if not ParticleConfig.validate_config(config):
		emit_signal("configuration_error", "Invalid particle configuration")
		return

	emitting = false
	amount = 0
	restart()

	# Apply configuration
	if config.has("emission_rate"):
		emission_rate = config["emission_rate"]
	if config.has("lifetime"):
		lifetime = config["lifetime"]
	if config.has("initial_velocity"):
		initial_velocity = config["initial_velocity"]
	if config.has("spread"):
		spread = config["spread"]
	if config.has("gravity"):
		gravity = config["gravity"]
	if config.has("texture_path"):
		if ResourceLoader.exists(config["texture_path"]):
			var texture = load(config["texture_path"])
			if texture:
				particle_material = StandardMaterial3D.new()
				particle_material.albedo_texture = texture
				particle_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				particle_material.blend_mode = config.get("blend_mode", GPUParticles3D.BLEND_MODE_MIX)
	if config.has("color"):
		color = config["color"]
	if config.has("scale"):
		scale = Vector3(config["scale"], config["scale"], config["scale"])

func start_emission():
	if not _active:
		_active = true
		emitting = true
		visible = true
		_set_process(true)

func stop_emission():
	_active = false
	emitting = false
	visible = false
	_set_process(false)
	if auto_release:
		emit_signal("emitter_finished")

func reset():
	stop_emission()
	config = _original_config.duplicate()
	_apply_config()

func _on_timer_timeout():
	stop_emission()