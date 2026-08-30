extends RefCounted
## Handles damage application between entities (player, enemies, projectiles).
## Centralized to ensure consistent damage calculations and effects.

const CollisionLayers := preload("res://scripts/collision_system/collision_layers.gd")

# Damage types (for potential future expansions like fire/ice damage)
enum DamageType { NORMAL, PIERCING, EXPLOSIVE }

# Damage result structure
class_name DamageResult
extends RefCounted
var damage_dealt: float
var was_critical: bool
var was_blocked: bool

## Apply damage from a projectile to a target.
## Returns a DamageResult with details about the damage applied.
func apply_projectile_damage(
	projectile: Node,
	target: Node,
	base_damage: float,
	damage_type: DamageType = DamageType.NORMAL
) -> DamageResult:
	var result := DamageResult.new()
	result.damage_dealt = base_damage
	result.was_critical = false
	result.was_blocked = false

	# Check if target is invulnerable (e.g., during spawn/despawn animations)
	if target.has_method("is_invulnerable") and target.is_invulnerable():
		result.damage_dealt = 0.0
		result.was_blocked = true
		return result

	# Apply damage modifiers (e.g., player upgrades, enemy weaknesses)
	if target.has_method("get_damage_modifier"):
		var modifier := target.get_damage_modifier(damage_type)
		result.damage_dealt *= modifier

	# Clamp damage to avoid negative values
	result.damage_dealt = max(0.0, result.damage_dealt)

	# Apply the damage to the target
	if target.has_method("take_damage"):
		target.take_damage(result.damage_dealt)

	# Check for critical hits (10% chance for now)
	if randf() < 0.1:
		result.was_critical = true
		result.damage_dealt *= 1.5

	return result

## Apply damage from the player to an enemy (e.g., direct collision).
func apply_player_damage(player: Node, enemy: Node, base_damage: float) -> DamageResult:
	return apply_projectile_damage(player, enemy, base_damage, DamageType.NORMAL)

## Apply damage from an enemy to the player.
func apply_enemy_damage(enemy: Node, player: Node, base_damage: float) -> DamageResult:
	return apply_projectile_damage(enemy, player, base_damage, DamageType.NORMAL)