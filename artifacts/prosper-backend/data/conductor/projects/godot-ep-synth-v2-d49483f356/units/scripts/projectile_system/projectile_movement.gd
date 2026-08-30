extends RefCounted

const Projectile = preload("res://scripts/projectile_system/projectile.gd")
var projectile: Projectile

func _init(p: Projectile):
	projectile = p

func update(delta: float):
	var direction = projectile.global_position.direction_to(get_global_mouse_position())
	projectile.global_position += direction * projectile.speed * delta
	projectile.global_rotation = direction.angle()