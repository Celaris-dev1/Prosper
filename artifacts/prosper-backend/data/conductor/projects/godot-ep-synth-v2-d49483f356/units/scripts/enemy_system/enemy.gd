extends CharacterBody2D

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
    if sprite:
        sprite.visible = true
    if collision_shape:
        collision_shape.set_deferred("disabled", false)
    movement_pattern = EnemyMovement.new(self)
    state_machine = EnemyStateMachine.new(self, movement_pattern)
    add_child(movement_pattern)
    add_child(state_machine)
    _setup_screen_bounds()
    state_machine.start()

func _setup_screen_bounds():
    var viewport = get_viewport_rect()
    screen_bounds = Rect2(viewport.position - Vector2(screen_exit_margin, screen_exit_margin),
                          viewport.size + Vector2(screen_exit_margin * 2, screen_exit_margin * 2))

func _physics_process(delta):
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
    if sprite:
        sprite.visible = false
    if collision_shape:
        collision_shape.set_deferred("disabled", true)
    queue_free()

func get_damage() -> int:
    return damage

func get_score_value() -> int:
    return score_value