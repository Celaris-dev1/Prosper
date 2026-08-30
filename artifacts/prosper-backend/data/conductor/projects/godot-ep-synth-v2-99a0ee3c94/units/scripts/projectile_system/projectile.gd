extends Area2D

const ProjectileMovement = preload("res://scripts/projectile_system/projectile_movement.gd")
@export var speed: float = 400.0
@export var damage: int = 1
@export var owner: String = ""  # "player" or "enemy"
@export var lifetime: float = 5.0
@export var sprite_path: String = "res://assets/sprites/projectile.png"

var movement: ProjectileMovement
var collision: ProjectileCollision
var time_alive: float = 0.0

func _ready():
	movement = ProjectileMovement.new(self)
	collision = ProjectileCollision.new(self)
	add_to_group("projectiles")
	$Sprite2D.texture = load(sprite_path)
	$CollisionShape2D.shape = CircleShape2D.new()
	$CollisionShape2D.shape.radius = 8.0

func _process(delta: float):
	time_alive += delta
	if time_alive >= lifetime:
		queue_free()
	movement.update(delta)

func _on_body_entered(body: Node2D):
	collision.handle_collision(body)