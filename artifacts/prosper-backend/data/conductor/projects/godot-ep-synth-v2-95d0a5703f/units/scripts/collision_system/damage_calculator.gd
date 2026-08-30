extends RefCounted
class_name DamageCalculator

const CollisionConstants = preload("res://scripts/collision_system/collision_constants.gd")
const CollisionConstants := preload("res://scripts/collision_system/collision_constants.gd")

# Calculates damage with optional critical hit
func calculate_damage(base_damage: float, is_critical: bool = false) -> float:
	var damage := base_damage
	if is_critical:
		damage *= CollisionConstants.CRITICAL_MULTIPLIER
	return damage

# Applies damage resistance (0-1 where 0 = immune, 1 = full damage)
func apply_resistance(damage: float, resistance: float) -> float:
	return damage * (1.0 - clamp(resistance, 0.0, 1.0))

# Calculates damage with armor penetration
func calculate_with_penetration(base_damage: float, armor: float, penetration: float) -> float:
	var effective_armor := max(armor - penetration, 0.0)
	return apply_resistance(base_damage, effective_armor / 100.0)