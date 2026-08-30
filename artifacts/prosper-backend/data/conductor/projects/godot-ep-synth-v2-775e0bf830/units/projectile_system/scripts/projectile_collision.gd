extends Node
class_name ProjectileCollision

# Handles collision detection and resolution for projectiles
# Separated from Projectile for cleaner code and better pooling support

signal projectile_hit(projectile: Projectile, target: Node2D)

func resolve_collision(projectile: Projectile, target: Node2D) -> bool:
	if not is_instance_valid(projectile) or not is_instance_valid(target):
		return false

	# Check if target is valid and can be hit
	if not _is_valid_target(target):
		return false

	# Emit hit signal
	projectile_hit.emit(projectile, target)

	# Apply damage if target has health
	if target.has_method("take_damage"):
		target.take_damage(projectile.damage)

	return true

func _is_valid_target(target: Node2D) -> bool:
	# Basic validation - can be extended
	if not is_instance_valid(target):
		return false

	# Check if target is in the correct collision layer
	var target_layer = target.get_collision_layer()
	var projectile_layer = 0
	if target is Player:
		projectile_layer = ProjectileConstants.COLLISION_MASK_ENEMY | ProjectileConstants.COLLISION_MASK_BOSS
	elif target is Enemy or target.is_in_group("enemies"):
		projectile_layer = ProjectileConstants.COLLISION_MASK_PLAYER
	elif target.is_in_group("bosses"):
		projectile_layer = ProjectileConstants.COLLISION_MASK_PLAYER

	return (target_layer & projectile_layer) != 0