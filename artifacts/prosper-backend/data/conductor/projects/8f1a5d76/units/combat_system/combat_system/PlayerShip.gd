extends KinematicBody2D

var health = 3
var max_health = 3
var speed = 300

func _physics_process(delta):
    var velocity = Vector2()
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

func take_damage(amount):
    health -= amount
    if health <= 0:
        # Game Over Logic
        print("Game Over")
        queue_free()