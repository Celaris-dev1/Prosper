extends KinematicBody2D

var speed = 200
var lives = 3
var current_animation = "idle"

onready var animation_state = $AnimationPlayer
onready var camera = $Camera2D

func _physics_process(delta):
    var velocity = Vector2.ZERO
    
    if Input.is_action_pressed("ui_right"):
        velocity.x += 1
    if Input.is_action_pressed("ui_left"):
        velocity.x -= 1
    if Input.is_action_pressed("ui_down"):
        velocity.y += 1
    if Input.is_action_pressed("ui_up"):
        velocity.y -= 1

    velocity = velocity.normalized() * speed

    move_and_slide(velocity)

    # Animation State Machine
    if velocity != Vector2.ZERO:
        current_animation = "move"
    else:
        current_animation = "idle"
    
    animation_state.play(current_animation)

    # Camera Follow
    camera.smooth_track(self)

func take_damage(amount):
    lives -= amount
    if lives <= 0:
        # Game Over Logic
        pass