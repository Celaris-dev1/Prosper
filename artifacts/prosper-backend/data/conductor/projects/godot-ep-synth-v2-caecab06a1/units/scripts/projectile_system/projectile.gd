extends Area2D

const ProjectileCollision = preload("res://scripts/projectile_system/projectile_collision.gd")
const ProjectileMovement = preload("res://scripts/projectile_system/projectile_movement.gd")
@export var speed: float = 400.0
@export var damage: int = 1
@export var owner: Node2D
@export var lifetime: float = 5.0

var time_alive: float = 0.0
var direction: Vector2 = Vector2.RIGHT

func _ready():
	$CollisionShape2D.shape.radius = 4.0
	rotate(direction.angle())
	ProjectileMovement.apply_movement(self, direction)

func _process(delta):
	time_alive += delta
	if time_alive >= lifetime:
		queue_free()
		ProjectilePool.return_to_pool(self)

func _on_body_entered(body: Node2D):
	if body == owner:
		return
	if body.is_in_group("enemies") and owner.is_in_group("player"):
		ProjectileCollision.handle_hit(self, body)
	elif body.is_in_group("player") and owner.is_in_group("enemies"):
		ProjectileCollision.handle_hit(self, body)
	else:
		return
	queue_free()
	ProjectilePool.return_to_pool(self)