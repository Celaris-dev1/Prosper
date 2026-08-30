extends RefCounted

class_name StaminaManager

const Constants := preload("res://systems/player_controller/constants.gd")

var current_stamina: float = Constants.MAX_STAMINA
var is_recovering: bool = false
var last_depletion_time: float = 0.0

func _init() -> void:
	current_stamina = Constants.MAX_STAMINA

func update(delta: float) -> void:
	if is_recovering and current_stamina < Constants.MAX_STAMINA:
		current_stamina += Constants.STAMINA_REGEN_RATE * delta
		current_stamina = min(current_stamina, Constants.MAX_STAMINA)

func can_perform_action(cost: float) -> bool:
	return current_stamina >= cost

func deplete(cost: float) -> bool:
	if not can_perform_action(cost):
		return false
	current_stamina -= cost
	last_depletion_time = Time.get_ticks_msec() / 1000.0
	is_recovering = true
	return true

func start_recovery() -> void:
	is_recovering = true

func stop_recovery() -> void:
	is_recovering = false

func get_stamina() -> float:
	return current_stamina

func get_stamina_percentage() -> float:
	return current_stamina / Constants.MAX_STAMINA

func is_low() -> bool:
	return current_stamina <= Constants.STAMINA_MINOR_THRESHOLD