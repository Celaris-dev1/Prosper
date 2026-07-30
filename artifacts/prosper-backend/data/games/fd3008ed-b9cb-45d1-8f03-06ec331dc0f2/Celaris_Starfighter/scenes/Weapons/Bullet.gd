extends Area3D
class_name Bullet

@export var damage: float = 25.0
@export var lifetime: float = 3.0
@export var velocity: Vector3 = Vector3.ZERO

var _timer: float = 0.0

func _ready() -> void:
	body_entered.connect(_on_body_entered)
	$CollisionShape3D.position = Vector3(0, 0, 0)

func _physics_process(delta: float) -> void:
	_timer += delta
	position += velocity * delta
	
	if _timer >= lifetime:
		queue_free()

func _on_body_entered(body: Node3D) -> void:
	if body is BasicEnemy:
		body.take_damage(damage)
		queue_free()
	elif body is PlayerShip:
		# Friendly fire check could go here
		queue_free()