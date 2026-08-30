extends RefCounted
class_name DamageCalculator

## DamageCalculator.gd
## Handles all damage calculations between entities.
## Uses DamageType for different damage modifiers.

@export var debug_damage: bool = false

## Predefined damage modifiers for each damage type against entity types
const DAMAGE_MODIFIERS: Dictionary = {
	"player": {
		DamageType.KINETIC: 1.0,
		DamageType.ENERGY: 0.8,
		DamageType.EXPLOSIVE: 1.5,
		DamageType.PIERCING: 1.2,
	},
	"enemy": {
		DamageType.KINETIC: 1.0,
		DamageType.ENERGY: 1.2,
		DamageType.EXPLOSIVE: 0.8,
		DamageType.PIERCING: 1.5,
	},
	"boss": {
		DamageType.KINETIC: 0.7,
		DamageType.ENERGY: 1.0,
		DamageType.EXPLOSIVE: 1.3,
		DamageType.PIERCING: 0.9,
	},
}

## Predefined resistances for each entity type
const RESISTANCES: Dictionary = {
	"player": {
		DamageType.KINETIC: 0.0,
		DamageType.ENERGY: 0.1,
		DamageType.EXPLOSIVE: -0.1,  # Negative = vulnerability
		DamageType.PIERCING: 0.05,
	},
	"enemy": {
		DamageType.KINETIC: 0.0,
		DamageType.ENERGY: -0.1,
		DamageType.EXPLOSIVE: 0.1,
		DamageType.PIERCING: -0.15,
	},
	"boss": {
		DamageType.KINETIC: 0.2,
		DamageType.ENERGY: 0.0,
		DamageType.EXPLOSIVE: -0.1,
		DamageType.PIERCING: 0.1,
	},
}

## Calculate final damage after all modifiers
## @param base_damage: The base damage value
## @param damage_type: The type of damage (DamageType enum)
## @param target_type: The type of target ("player", "enemy", "boss")
## @param attacker_stats: Optional dictionary with attacker stats (e.g., {"damage_bonus": 0.1})
## @param target_stats: Optional dictionary with target stats (e.g., {"defense": 10})
func calculate_damage(
	base_damage: float,
	damage_type: int,
	target_type: String,
	attacker_stats: Dictionary = {},
	target_stats: Dictionary = {}
) -> float:
	var damage: float = base_damage

	# Apply damage type modifier
	if DAMAGE_MODIFIERS.has(target_type) and DAMAGE_MODIFIERS[target_type].has(damage_type):
		damage *= DAMAGE_MODIFIERS[target_type][damage_type]

	# Apply resistance
	if RESISTANCES.has(target_type) and RESISTANCES[target_type].has(damage_type):
		var resistance: float = RESISTANCES[target_type][damage_type]
		damage *= (1.0 - resistance)

	# Apply attacker damage bonus
	if attacker_stats.has("damage_bonus"):
		damage *= (1.0 + attacker_stats["damage_bonus"])

	# Apply target defense
	if target_stats.has("defense"):
		var defense_reduction: float = target_stats["defense"] / (target_stats["defense"] + 100.0)
		damage *= (1.0 - defense_reduction)

	# Ensure minimum damage of 0.1 to prevent zero-damage hits
	damage = max(damage, 0.1)

	if debug_damage:
		print("Damage calculation - Base: %s, Type: %s, Target: %s, Final: %s" % [base_damage, damage_type, target_type, damage])

	return damage

## Calculate area damage (for explosions)
## @param center: The center position of the explosion
## @param radius: The radius of the explosion
## @param base_damage: The base damage at the center
## @param damage_type: The type of damage
## @param targets: Array of targets (must have "position" and "type" properties)
## @param falloff: Damage falloff factor (0.0 = no falloff, 1.0 = linear falloff)
func calculate_area_damage(
	center: Vector2,
	radius: float,
	base_damage: float,
	damage_type: int,
	targets: Array,
	falloff: float = 0.5
) -> Dictionary:
	var results: Dictionary = {}
	var radius_squared: float = radius * radius

	for target in targets:
		if not target.has("position") or not target.has("type"):
			continue

		var distance_squared: float = center.distance_squared_to(target["position"])
		if distance_squared > radius_squared:
			continue

		var distance_factor: float = 1.0 - (distance_squared / radius_squared) * falloff
		var damage: float = base_damage * distance_factor

		results[target] = calculate_damage(damage, damage_type, target["type"])

	return results

## Get damage multiplier for a specific damage type against a target type
func get_damage_multiplier(damage_type: int, target_type: String) -> float:
	if DAMAGE_MODIFIERS.has(target_type) and DAMAGE_MODIFIERS[target_type].has(damage_type):
		return DAMAGE_MODIFIERS[target_type][damage_type]
	return 1.0

## Get resistance value for a specific damage type against a target type
func get_resistance(damage_type: int, target_type: String) -> float:
	if RESISTANCES.has(target_type) and RESISTANCES[target_type].has(damage_type):
		return RESISTANCES[target_type][damage_type]
	return 0.0