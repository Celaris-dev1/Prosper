extends CharacterBody2D

class_name Enemy

const EnemyMovement = preload("res://scripts/enemy_system/enemy_movement.gd")
const EnemyStateMachine = preload("res://scripts/enemy_system/enemy_states.gd")
@export var speed: float = 100.0
@export var health: int = 100
@export var damage: int = 10
@export var score_value: int = 50
@export var sprite: Sprite2D
@export var collision_shape: CollisionShape2D
@export var movement_pattern: EnemyMovement
@export var state_machine: EnemyStateMachine

var is_active: bool = true
var screen_exit_margin: float = 50.0
var screen_bounds: Rect2

func _ready():
    if sprite == null:
        push_error("Enemy: Sprite2D node not assigned")
        queue_free()
    if collision_shape == null:
        push_error("Enemy: CollisionShape2D node not assigned")
        queue_free()
    if movement_pattern == null:
        movement_pattern = EnemyMovement.new(self)
    if state_machine == null:
        state_machine = EnemyStateMachine.new(self)
    _setup_screen_bounds()

func _setup_screen_bounds():
    var viewport = get_viewport_rect()
    screen_bounds = Rect2(-screen_exit_margin, -screen_exit_margin,
                          viewport.size.x + screen_exit_margin * 2,
                          viewport.size.y + screen_exit_margin * 2)

func _physics_process(delta: float):
    if not is_active:
        return
    state_machine.update(delta)
    movement_pattern.update(delta)
    _check_screen_exit()

func _check_screen_exit():
    if not screen_bounds.has_point(global_position):
        queue_free()

func take_damage(amount: int):
    health -= amount
    if health <= 0:
        die()

func die():
    is_active = false
    queue_free()

func _on_body_entered(body: Node2D):
    if body.is_in_group("player"):
        body.take_damage(damage)
        die()