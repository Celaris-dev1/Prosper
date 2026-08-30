extends Node

class_name EnemyAI

var enemy: KinematicBody2D
var patrol_points: PackedScene
var aggro_radius: float = 100.0
var attack_cooldown: float = 2.0
var difficulty_scale: float = 1.0

var current_patrol_index: int = 0
var is_aggroed: bool = false
var can_attack: bool = true

func _ready():
    patrol_points = load("res://enemy_ai/patrol_points.tres")
    enemy = get_parent()

func update(delta):
    if not is_aggroed:
        patrol(delta)
    else:
        pursue_player(delta)
        attempt_attack()

func patrol(delta):
    var target_position = patrol_points.get_node("PatrolPoint").global_position
    if (enemy.global_position - target_position).length() < 10:
        current_patrol_index = (current_patrol_index + 1) % patrol_points.get_child_count()
        target_position = patrol_points.get_child(current_patrol_index).global_position
    enemy.move_toward(target_position, delta * difficulty_scale * 50)

func pursue_player(delta):
    var player = get_tree().get_nodes_in_group("player")[0]
    var direction = (player.global_position - enemy.global_position).normalized()
    enemy.move_and_slide(direction * difficulty_scale * 100)

func attempt_attack():
    if can_attack:
        can_attack = false
        get_tree().call_deferred("add_child", load("res://enemy_ai/EnemyProjectile.gd").instantiate())
        yield(get_tree(), "idle_frame")
        can_attack = true
        yield(get_tree(), "idle_frame", attack_cooldown)

func on_aggro_area_entered(area):
    if area.is_in_group("player_attack"):
        is_aggroed = true

func on_aggro_area_exited(area):
    if area.is_in_group("player"):
        is_aggroed = false