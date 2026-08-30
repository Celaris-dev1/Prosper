extends Node
class_name LevelManager

signal level_completed(level_id: int)
signal level_failed
signal portal_activated

@export var current_level: int = 1
@export var total_levels: int = 3
@export var portal_activation_delay: float = 1.0

var portal_timer: float = 0.0
var portal_activated_internal: bool = false

func _ready() -> void:
	pass

func _process(delta: float) -> void:
	if portal_activated_internal:
		portal_timer += delta
		if portal_timer >= portal_activation_delay:
			portal_timer = 0.0
			portal_activated_internal = false
			portal_activated.emit()
			advance_level()

func activate_portal() -> void:
	portal_activated_internal = true
	portal_timer = 0.0

func advance_level() -> void:
	current_level += 1
	if current_level > total_levels:
		current_level = 1
	level_completed.emit(current_level)

func retry_level() -> void:
	level_failed.emit()

func load_level(level_id: int) -> bool:
	if level_id < 1 or level_id > total_levels:
		return false
	current_level = level_id
	return true

func get_current_level() -> int:
	return current_level

func get_total_levels() -> int:
	return total_levels