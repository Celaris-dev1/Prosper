extends RefCounted

class_name ProjectileMovement

static func apply_movement(projectile: Projectile, direction: Vector2) -> void:
	projectile.direction = direction
	projectile.velocity = direction * projectile.speed