extends CharacterBody2D

class_name Ball

@export var speed: float = PhysicsConstants.BALL_SPEED
@export var radius: float = PhysicsConstants.BALL_RADIUS
@export var max_bounce_angle: float = PhysicsConstants.MAX_BOUNCE_ANGLE

var direction: Vector2 = Vector2.RIGHT
var is_launched: bool = false

func _ready():
    position = Vector2(
        PhysicsConstants.SCREEN_WIDTH / 2,
        PhysicsConstants.SCREEN_HEIGHT / 2
    )

func launch(initial_direction: Vector2 = Vector2.RIGHT):
    direction = initial_direction.normalized()
    is_launched = true

func _physics_process(delta):
    if not is_launched:
        return
    velocity = direction * speed
    move_and_slide()

func bounce(off_normal: Vector2):
    direction = direction.bounce(off_normal)
    # Ensure angle stays within plausible bounds
    var angle: float = direction.angle()
    angle = clamp(angle, -max_bounce_angle, max_bounce_angle)
    direction = Vector2(cos(angle), sin(angle)).normalized()

func reset():
    position = Vector2(
        PhysicsConstants.SCREEN_WIDTH / 2,
        PhysicsConstants.SCREEN_HEIGHT / 2
    )
    direction = Vector2.RIGHT
    is_launched = false
    velocity = Vector2.ZERO