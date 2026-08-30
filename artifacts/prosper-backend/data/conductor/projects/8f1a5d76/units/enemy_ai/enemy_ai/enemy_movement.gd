extends KinematicBody2D

var speed = 100
var acceleration = 2000

func move_towards(target):
    var direction = (target - get_position()).normalized()
    velocity = velocity.move_toward(direction * speed, acceleration)
    move_and_slide()