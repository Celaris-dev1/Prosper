extends RefCounted

const EnemyMovement = preload("res://scripts/enemy_system/enemy_movement.gd")
enum State { IDLE, CHASING, FLEEING, ATTACKING }

var current_state: State = State.IDLE
var enemy: CharacterBody2D
var chase_range: float = 300.0
var flee_range: float = 100.0
var attack_range: float = 50.0
var player: Node2D = null

func _init(enemy_node: CharacterBody2D):
    enemy = enemy_node
    player = _find_player()

func _find_player() -> Node2D:
    var player_nodes = get_tree().get_nodes_in_group("player")
    if player_nodes.size() > 0:
        return player_nodes[0] as Node2D
    return null

func update(delta: float):
    if player == null:
        player = _find_player()
        return

    var distance_to_player = enemy.global_position.distance_to(player.global_position)
    var new_state = _determine_state(distance_to_player)

    if new_state != current_state:
        _transition_to(new_state)
        current_state = new_state

    _execute_state(delta, distance_to_player)

func _determine_state(distance: float) -> State:
    if distance <= attack_range:
        return State.ATTACKING
    elif distance <= flee_range:
        return State.FLEEING
    elif distance <= chase_range:
        return State.CHASING
    else:
        return State.IDLE

func _transition_to(new_state: State):
    match new_state:
        State.IDLE:
            pass
        State.CHASING:
            pass
        State.FLEEING:
            pass
        State.ATTACKING:
            pass

func _execute_state(delta: float, distance: float):
    match current_state:
        State.IDLE:
            pass
        State.CHASING:
            _chase_player()
        State.FLEEING:
            _flee_from_player()
        State.ATTACKING:
            _attack_player()

func _chase_player():
    if enemy.has_method("set_movement_target"):
        enemy.call("set_movement_target", player)
        if enemy.movement_pattern:
            enemy.movement_pattern.movement_type = EnemyMovement.MovementType.CHASE

func _flee_from_player():
    if enemy.movement_pattern:
        var direction_away = (enemy.global_position - player.global_position).normalized()
        enemy.movement_pattern.direction = direction_away
        enemy.movement_pattern.movement_type = EnemyMovement.MovementType.STRAIGHT

func _attack_player():
    pass