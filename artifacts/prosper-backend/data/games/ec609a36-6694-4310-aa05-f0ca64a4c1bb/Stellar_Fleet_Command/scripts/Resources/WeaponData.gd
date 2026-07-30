extends Resource

@export var name: String = "Laser Cannon"
@export var damage: float = 10.0
@export var fire_rate: float = 0.5 # Seconds between shots
@export var projectile_speed: float = 400.0
@export var color: Color = Color(0.2039, 0.5961, 0.8588) # Primary Blue
@export var icon_texture: Texture2D = null