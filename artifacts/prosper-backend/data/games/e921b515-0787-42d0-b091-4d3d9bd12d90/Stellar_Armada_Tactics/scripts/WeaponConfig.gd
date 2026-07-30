class_name WeaponConfig
extends Resource

@export_group("Core Stats")
@export var name: String = "Plasma Rifle"
@export var damage: float = 10.0
@export var fire_rate: float = 0.5 # Seconds between shots
@export var projectile_speed: float = 400.0
@export var range: float = 800.0
@export var spread: float = 0.1 # Radians

@export_group("Visuals")
@export var projectile_color: Color = Color.CYAN
@export var projectile_shape: Texture2D = null

@export_group("Audio")
@export var fire_sound: AudioStream = null
@export var hit_sound: AudioStream = null

func get_fire_delay() -> float:
	return fire_rate