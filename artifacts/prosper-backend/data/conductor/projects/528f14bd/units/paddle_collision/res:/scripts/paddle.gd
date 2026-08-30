extends CharacterBody2D

class_name Paddle

@export var speed: float = PhysicsConstants.PADDLE_SPEED
@export var screen_width: float = PhysicsConstants.SCREEN_WIDTH
@export var paddle_width: float = PhysicsConstants.PADDLE_WIDTH
@export var margin: float = PhysicsConstants.PADDLE_MARGIN

func _ready():
    position.x = screen_width / 2

func _physics_process(delta):
    var input_dir: float = Input.get_axis("ui_left", "ui_right")
    velocity.x = input_dir * speed
    _clamp_position()
    move_and_slide()

func _clamp_position():
    position.x = clamp(
        position.x,
        margin + paddle_width / 2,
        screen_width - margin - paddle_width / 2
    )

func get_center_position() -> Vector2:
    return position + Vector2(paddle_width / 2, 0)