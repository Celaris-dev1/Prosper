extends Node

# Manages breach detection, severity tracking, and repair validation.
# Emits signals for castle.gd to react to breach state changes.

signal breach_started(position: Vector2, severity: float)
signal breach_ended(position: Vector2)

@export var breach_threshold: float = 200.0  # Damage threshold to trigger breach
@export var breach_severity_scale: float = 0.1  # Scales damage to severity

var active_breaches: Dictionary = {}  # key: position (stringified), value: severity

func check_breach(position: Vector2, damage: float) -> void:
	var pos_key: String = str(position)
	var severity: float = damage * breach_severity_scale

	if damage >= breach_threshold:
		if not active_breaches.has(pos_key):
			active_breaches[pos_key] = severity
			breach_started.emit(position, severity)
		else:
			# Update existing breach severity
			active_breaches[pos_key] += severity
			breach_started.emit(position, active_breaches[pos_key])

func repair_breach(position: Vector2) -> bool:
	var pos_key: String = str(position)
	if active_breaches.has(pos_key):
		active_breaches.erase(pos_key)
		breach_ended.emit(position)
		return true
	return false

func get_active_breaches() -> Array:
	var breaches: Array = []
	for pos_key in active_breaches:
		var position: Vector2 = Vector2.from_string(pos_key)
		breaches.append({"position": position, "severity": active_breaches[pos_key]})
	return breaches