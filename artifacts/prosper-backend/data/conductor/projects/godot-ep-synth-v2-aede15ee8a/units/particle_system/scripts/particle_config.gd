extends RefCounted

## Particle configuration constants and validation
class_name ParticleConfig

# Default particle configurations
const DEFAULT_EXPLOSION := {
	"emission_rate": 100.0,
	"lifetime": 0.5,
	"initial_velocity": 5.0,
	"spread": PI,
	"gravity": Vector3(0, -10.0, 0),
	"texture_path": "res://assets/particles/explosion.png",
	"color": Color(1, 0.5, 0),
	"scale": 0.5,
	"blend_mode": GPUParticles3D.BLEND_MODE_ADD
}

const DEFAULT_TRAIL := {
	"emission_rate": 50.0,
	"lifetime": 0.2,
	"initial_velocity": 2.0,
	"spread": 0.1,
	"gravity": Vector3.ZERO,
	"texture_path": "res://assets/particles/trail.png",
	"color": Color(0, 1, 1),
	"scale": 0.2,
	"blend_mode": GPUParticles3D.BLEND_MODE_MIX
}

# Validate particle configuration
static func validate_config(config: Dictionary) -> bool:
	if not config.has("emission_rate") or config["emission_rate"] <= 0:
		return false
	if not config.has("lifetime") or config["lifetime"] <= 0:
		return false
	if not config.has("texture_path") or not ResourceLoader.exists(config["texture_path"]):
		return false
	return true

# Get default config for particle type
static func get_default(type: String) -> Dictionary:
	match type:
		"explosion":
			return DEFAULT_EXPLOSION.duplicate()
		"trail":
			return DEFAULT_TRAIL.duplicate()
		_:
			return DEFAULT_EXPLOSION.duplicate()