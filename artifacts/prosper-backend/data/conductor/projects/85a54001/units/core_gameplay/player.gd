class_name Player
extends CharacterBody3D

signal hit_obstacle
signal collected_orb

@export var speed: float = 10.0
@export var acceleration: float = 5.0
@export var damping: float = 0.9

var input_vector: Vector2 = Vector2.ZERO

func _ready() -> void:
	# Connect the Area3D child for collision detection
	var area = $CollisionArea
	if area:
		area.body_entered.connect(_on_body_entered)

func _physics_process(delta: float) -> void:
	input_vector = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	var target_velocity = Vector3(input_vector.x, input_vector.y, 0) * speed
	velocity = velocity.lerp(target_velocity, acceleration * delta)
	if input_vector == Vector2.ZERO:
		velocity *= damping
	move_and_slide()

func _on_body_entered(body: Node) -> void:
	if body is Obstacle:
		hit_obstacle.emit()
	elif body is EnergyOrb:
		collected_orb.emit()
		body.queue_free()