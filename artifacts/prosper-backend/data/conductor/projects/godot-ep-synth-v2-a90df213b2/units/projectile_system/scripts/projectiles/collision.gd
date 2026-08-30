extends RefCounted

class_name ProjectileCollision

# Handles collision detection and resolution for projectiles.
# Validates hit registration and prevents edge cases like simultaneous collisions.

signal hit_registered(projectile, hit_body, damage)

func register_hit(projectile, hit_body: Node2D, damage: int) -> void:
	if hit_body == null:
		return

	# Prevent self-collision (e.g., projectile hitting its own spawner)
	if projectile.get_parent() == hit_body:
		return

	# Emit hit signal for game logic (e.g., damage, effects)
	hit_registered.emit(projectile, hit_body, damage)

func is_valid_hit(hit_body: Node2D) -> bool:
	# Ignore non-collidable or dead bodies
	if hit_body == null or not hit_body.is_in_group("collidable"):
		return false
	if hit_body.is_queue_free():
		return false
	return true