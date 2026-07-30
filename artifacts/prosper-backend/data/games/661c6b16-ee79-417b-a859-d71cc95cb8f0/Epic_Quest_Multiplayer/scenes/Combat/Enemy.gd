extends CharacterBody2D

signal enemy_died(enemy_id: int)

@export var hp: int = 50
@export var damage: int = 5
@export var speed: float = 100.0

var target: Node2D = null

func _ready() -> void:
	$HealthBar.max_value = hp
	$HealthBar.value = hp

func _physics_process(delta: float) -> void:
	if target:
		var dir = (target.global_position - global_position).normalized()
		velocity = dir * speed
		move_and_slide()
		
		if global_position.distance_to(target.global_position) < 30.0:
			target.take_damage(damage)

func find_target() -> void:
	var players = get_tree().get_nodes_in_group("player")
	if not players.is_empty():
		target = players[0]

func take_damage(amount: int) -> void:
	hp -= amount
	$HealthBar.value = hp
	if hp <= 0:
		die()

func die() -> void:
	enemy_died.emit(get_instance_id())
	queue_free()