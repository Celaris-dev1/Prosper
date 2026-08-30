extends Control

# Health Bar - Manages health bar rendering and updates
@onready var bg_texture: TextureRect = $HealthBarBG
@onready var fg_texture: TextureRect = $HealthBarFG

@export var max_width: float = 200.0
@export var height: float = 20.0

func _ready() -> void:
	# Initialize health bar dimensions
	bg_texture.size = Vector2(max_width, height)
	fg_texture.size = Vector2(max_width, height)

func update_health_bar(percent: float) -> void:
	# Update health bar fill percentage
	var new_width: float = max_width * percent
	fg_texture.size = Vector2(new_width, height)

	# Change color based on health percentage
	if percent > 0.6:
		fg_texture.modulate = Color(0, 1, 0, 1)  # Green
	elif percent > 0.3:
		fg_texture.modulate = Color(1, 1, 0, 1)  # Yellow
	else:
		fg_texture.modulate = Color(1, 0, 0, 1)  # Red