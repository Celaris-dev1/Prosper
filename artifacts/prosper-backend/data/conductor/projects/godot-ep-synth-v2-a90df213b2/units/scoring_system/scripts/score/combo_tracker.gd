extends RefCounted
class_name ComboTracker

# Tracks combo multipliers for consecutive kills
# Resets when no kills occur within the timeout period

const Constants := preload("res://scripts/score/constants.gd")

@export var current_combo: int = 0
@export var current_multiplier: float = Constants.COMBO_MULTIPLIER_START
var combo_timer: float = 0.0
var is_active: bool = false

func _process(delta: float) -> void:
	if not is_active:
		return

	combo_timer -= delta
	if combo_timer <= 0.0:
		_reset_combo()

func add_kill() -> void:
	is_active = true
	current_combo += 1
	combo_timer = Constants.COMBO_TIMEOUT_SECONDS

	# Update multiplier
	current_multiplier = min(
		Constants.COMBO_MULTIPLIER_START + (current_combo * Constants.COMBO_MULTIPLIER_INCREMENT),
		Constants.COMBO_MULTIPLIER_MAX
	)

func get_current_multiplier() -> float:
	return current_multiplier

func get_current_combo() -> int:
	return current_combo

func _reset_combo() -> void:
	current_combo = 0
	current_multiplier = Constants.COMBO_MULTIPLIER_START
	is_active = false

func reset() -> void:
	_reset_combo()
	combo_timer = 0.0