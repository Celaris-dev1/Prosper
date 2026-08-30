extends Node

const Enemy = preload("res://scripts/enemy_system/enemy.gd")
const EnemyMovement = preload("res://scripts/enemy_system/enemy_movement.gd")
enum State { IDLE, CHASE, FLEE, ATTACK, DESPAWN }

@export var enemy: Enemy
@export var movement: EnemyMovement
@export var current_state: State = State.IDLE
@export var chase_range: float = 300.0
@export var flee_range: float = 150.0
@export var attack_range: float = 100.0
@export var player: Node2D = null

func _ready():
    pass

func start():
    current_state = State.IDLE

func update(delta: float):
    if not enemy or not enemy.is_active:
        return
    _handle_state_transitions()
    _execute_state(delta)

func _handle_state_transitions():
    if not player:
        return

    var distance_to_player = enemy.global_position.distance_to(player.global_position)

    match current_state:
        State.IDLE:
            if distance_to_player <= chase_range:
                current_state = State.CHASE
                movement.set_target(player)
                movement.set_movement_pattern("chase")
            elif distance_to_player <= flee_range:
                current_state = State.FLEE
                movement.set_target(player)
                movement.set_movement_pattern("flee")
        State.CHASE:
            if distance_to_player <= attack_range:
                current_state = State.ATTACK
            elif distance_to_player > chase_range:
                current_state = State.IDLE
                movement.clear_target()
                movement.set_movement_pattern("linear")
        State.FLEE:
            if distance_to_player > flee_range:
                current_state = State.IDLE
                movement.clear_target()
                movement.set_movement_pattern("linear")
        State.ATTACK:
            if distance_to_player > attack_range:
                current_state = State.CHASE
        State.DESPAWN:
            pass

func _execute_state(delta: float):
    match current_state:
        State.IDLE:
            pass
        State.CHASE:
            pass
        State.FLEE:
            pass
        State.ATTACK:
            _attack()
        State.DESPAWN:
            enemy.die()

func _attack():
    if player:
        var damage_dealer = enemy.get_damage()
        player.take_damage(damage_dealer)

func set_player(target: Node2D):
    player = target