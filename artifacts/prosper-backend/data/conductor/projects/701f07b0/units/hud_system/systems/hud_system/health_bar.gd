extends Control

# HealthBar.gd - Visual representation of player health
signal health_updated(new_health: int, max_health: int)

@export var max_health: int = 100
@export var color_full: Color = Color.GREEN
@export var color_low: Color = Color.RED
@export var color_empty: Color = Color.DARK_GRAY
@export var bar_height: int = 20
@export var bar_width: int = 200
@export var show_text: bool = true
@export var text_color: Color = Color.WHITE

private var current_health: int = 0
private var health_bar: TextureProgressBar
private var health_label: Label

func _ready() -> void:
	health_bar = $HealthBar
	health_label = $HealthLabel
	_update_health_display()

func set_health(new_health: int) -> void:
	current_health = clamp(new_health, 0, max_health)
	_update_health_display()
	health_updated.emit(current_health, max_health)

func _update_health_display() -> void:
	if health_bar:
		health_bar.value = current_health
		health_bar.max_value = max_health
		# Update color based on health percentage
		var ratio: float = current_health / max_health
		if ratio > 0.5:
			health_bar.tint_color = color_full
		elif ratio > 0.25:
			health_bar.tint_color = color_full.lerp(color_low, (0.5 - ratio) * 4.0)
		else:
			health_bar.tint_color = color_low

	if health_label and show_text:
		health_label.text = str(current_health) + " / " + str(max_health)
		health_label.add_theme_color_override("font_color", text_color)

func set_max_health(new_max: int) -> void:
	max_health = new_max
	current_health = min(current_health, max_health)
	_update_health_display()