extends RefCounted
class_name ProjectileCollision

# Projectile collision handler for Godot Ep Synth V2
# Manages collision detection and resolution between projectiles and other entities

const Projectile = preload("res://scripts/projectile_system/projectile.gd")
static func handle_projectile_hit(projectile: Projectile, body: Node2D) -> bool:
	"""
	Handles collision between a projectile and another body.
	Returns true if collision was processed, false otherwise.
	"""
	if not projectile.is_active:
		return false

	# Check if body is valid and can take damage
	if not body or not body.is_in_group("damageable"):
		return false

	# Process damage
	if body.has_method("take_damage"):
		body.take_damage(projectile.damage, projectile.projectile_type)
		return true

	return false

static func check_simultaneous_collisions(projectile: Projectile, bodies: Array[Node2D]) -> Node2D:
	"""
	Handles simultaneous collisions by prioritizing the first valid hit.
	Returns the first valid body that should be hit.
	"""
	for body in bodies:
		if body and body.is_in_group("damageable"):
			return body
	return null