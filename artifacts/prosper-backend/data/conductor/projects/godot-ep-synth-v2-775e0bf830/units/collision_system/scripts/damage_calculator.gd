extends RefCounted

class_name DamageCalculator

## Centralized damage calculation system.
## Handles damage modifiers, resistances, and special effects.

@export var base_damage_multiplier: float = 1.0
@export var player_damage_multiplier: float = 1.0
@export var enemy_damage_multiplier: float = 1.0

var _random: RandomNumberGenerator

func _init() -> void:
	_random = RandomNumberGenerator.new()
	_random.randomize()

## Calculate final damage after all modifiers
func calculate_damage(
	raw_damage: int,
	damage_type: CollisionConstants.DamageType,
	target: Node2D,
	source: Node2D
) -> int:
	var damage: float = float(raw_damage)

	# Apply base multiplier
	damage *= base_damage_multiplier

	# Apply type-specific multipliers
	match damage_type:
		CollisionConstants.DamageType.PLAYER:
			damage *= player_damage_multiplier
		CollisionConstants.DamageType.ENEMY:
			damage *= enemy_damage_multiplier
		_:
			pass

	# Apply target-specific modifiers if available
	if target.has_method("get_damage_multiplier"):
		var target_multiplier: float = target.call("get_damage_multiplier", damage_type)
		damage *= target_multiplier

	# Apply source-specific modifiers if available
	if source.has_method("get_damage_bonus"):
		var source_bonus: float = source.call("get_damage_bonus", damage_type)
		damage *= (1.0 + source_bonus)

	# Add random variance (±10%)
	var variance: float = _random.randf_range(-0.1, 0.1)
	damage *= (1.0 + variance)

	return max(1, int(damage))

## Calculate critical hit chance (0-100)
func calculate_critical_chance(source: Node2D) -> float:
	if source.has_method("get_crit_chance"):
		return source.call("get_crit_chance")
	return 0.0

## Apply critical hit multiplier
func apply_critical_hit(damage: int, is_critical: bool) -> int:
	if not is_critical:
		return damage
	return int(damage * 1.5)