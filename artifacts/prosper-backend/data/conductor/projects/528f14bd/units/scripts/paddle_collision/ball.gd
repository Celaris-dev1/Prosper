extends CharacterBody2D

class_name Ball

const PhysicsConstants = preload("res://scripts/paddle_collision/physics_constants.gd")
@export var speed: float = PhysicsConstants.BALL_SPEED
@export var max_angle: float = PhysicsConstants.BALL_MAX_ANGLE
@export var initial_direction: Vector2 = PhysicsConstants.BALL_INITIAL_DIRECTION

var direction: Vector2 = Vector2.ZERO
var is_launched: bool = false

func _ready():
	# Start at paddle position (will be set by game loop)
	direction = initial_direction.normalized()
	velocity = direction * speed

func launch():
	is_launched = true
	velocity = direction * speed

func _physics_process(delta):
	if not is_launched:
		return

	# Apply velocity
	move_and_slide()

	# Handle screen edge collisions (top, left, right)
	if position.y <= 0:
		direction.y = abs(direction.y)  # Bounce down
		velocity.y = abs(velocity.y)
	if position.x <= 0 or position.x >= PhysicsConstants.SCREEN_WIDTH:
		direction.x = -direction.x  # Bounce horizontally
		velocity.x = -velocity.x

func deflect(relative_intersect: Vector2):
	# Calculate deflection angle based on where ball hits paddle
	var normalized_position = relative_intersect.x / (PhysicsConstants.PADDLE_WIDTH / 2)
	# Clamp to avoid extreme angles
	normalized_position = clamp(normalized_position, -1.0, 1.0)

	# Calculate new direction (angle from vertical)
	var angle: float = normalized_position * max_angle
	direction = Vector2(sin(angle), -cos(angle)).normalized()
	velocity = direction * speed