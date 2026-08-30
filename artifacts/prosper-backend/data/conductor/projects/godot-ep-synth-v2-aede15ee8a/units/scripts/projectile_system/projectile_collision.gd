
const Projectile = preload("res://scripts/projectile_system/projectile.gd")
var projectile: Projectile

func _init(p: Projectile):
    projectile = p

func handle_collision(body: Node2D):
    if not projectile.is_instance_valid():
        return
    # Prevent friendly fire
    if body.is_in_group("player") and projectile.owner == "player":
        return
    if body.is_in_group("enemies") and projectile.owner == "enemy":
        return
    # Valid hit - emit signal and despawn
    if body.is_in_group("player") or body.is_in_group("enemies"):
        body.take_damage(projectile.damage)
    projectile.queue_free()