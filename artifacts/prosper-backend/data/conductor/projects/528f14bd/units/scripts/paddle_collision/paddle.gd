extends CharacterBody2D

class_name Paddle

const PhysicsConstants = preload("res://scripts/paddle_collision/physics_constants.gd")
@export var speed: float = PhysicsConstants.PADDLE_SPEED
@export var screen_width: float = PhysicsConstants.SCREEN_WIDTH
@export var paddle_width: float = PhysicsConstants.PADDLE_WIDTH
@export var margin: float = PhysicsConstants.PADDLE_MARGIN

func _ready():
	# Ensure paddle starts centered at bottom
	position = Vector2(screen_width / 2, screen_height - paddle_height - margin)

func _physics_process(delta):
	var direction: float = 0.0
	if Input.is_action_pressed("move_right"):
		direction += 1.0
	if Input.is_action_pressed("move_left"):
		direction -= 1.0

	# Normalize diagonal input to prevent faster diagonal movement
	if direction != 0.0:
		direction = sign(direction)

	velocity.x = direction * speed
	velocity.y = 0.0

	# Clamp position to screen bounds
	var new_x = position.x + velocity.x * delta
	new_x = clamp(new_x, paddle_width / 2 + margin, screen_width - paddle_width / 2 - margin)
	position.x = new_x

	move_and_slide()