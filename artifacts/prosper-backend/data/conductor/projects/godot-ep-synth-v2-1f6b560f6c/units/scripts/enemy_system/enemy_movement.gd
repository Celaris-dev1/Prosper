extends Node

const Enemy = preload("res://scripts/enemy_system/enemy.gd")
@export var enemy: Enemy
@export var movement_speed: float = 100.0
@export var direction: Vector2 = Vector2.RIGHT
@export var movement_pattern_type: String = "linear"

var target_position: Vector2 = Vector2.ZERO
var is_chasing: bool = false
var chase_target: Node2D = null

func _ready():
    pass

func update(delta: float):
    if not enemy or not enemy.is_active:
        return
    match movement_pattern_type:
        "linear":
            _linear_movement(delta)
        "chase":
            _chase_movement(delta)
        "flee":
            _flee_movement(delta)
        "sinusoidal":
            _sinusoidal_movement(delta)
        _:
            _linear_movement(delta)

func set_movement_pattern(pattern_type: String):
    movement_pattern_type = pattern_type

func set_target(target: Node2D):
    chase_target = target
    is_chasing = true

func clear_target():
    chase_target = null
    is_chasing = false

func set_direction(new_direction: Vector2):
    direction = new_direction.normalized()

func _linear_movement(delta: float):
    enemy.velocity = direction * movement_speed
    enemy.move_and_slide()

func _chase_movement(delta: float):
    if chase_target:
        var target_dir = (chase_target.global_position - enemy.global_position).normalized()
        enemy.velocity = target_dir * movement_speed
        enemy.move_and_slide()
    else:
        _linear_movement(delta)

func _flee_movement(delta: float):
    if chase_target:
        var flee_dir = (enemy.global_position - chase_target.global_position).normalized()
        enemy.velocity = flee_dir * movement_speed
        enemy.move_and_slide()
    else:
        _linear_movement(delta)

func _sinusoidal_movement(delta: float):
    var time = Time.get_ticks_msec() / 1000.0
    var wave_direction = Vector2(cos(time * 2.0), sin(time * 1.5)).normalized()
    enemy.velocity = (direction + wave_direction * 0.5).normalized() * movement_speed
    enemy.move_and_slide()