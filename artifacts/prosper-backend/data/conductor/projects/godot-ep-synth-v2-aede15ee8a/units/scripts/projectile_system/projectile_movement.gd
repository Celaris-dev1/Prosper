extends RefCounted

const Projectile = preload("res://scripts/projectile_system/projectile.gd")
static func apply_movement(projectile: Projectile, direction: Vector2) -> void:
	projectile.direction = direction
	projectile.velocity = direction * projectile.speed