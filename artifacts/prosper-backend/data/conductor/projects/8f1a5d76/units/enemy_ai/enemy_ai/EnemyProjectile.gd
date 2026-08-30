extends Projectile

class_name EnemyProjectile

var speed: float = 200.0
var damage: int = 5

func _physics_process(delta):
    move_and_slide(Vector2.RIGHT * speed * delta)

func on_projectile_body_entered(body):
    if body.is_in_group("player"):
        body.take_damage(damage)
        queue_free()