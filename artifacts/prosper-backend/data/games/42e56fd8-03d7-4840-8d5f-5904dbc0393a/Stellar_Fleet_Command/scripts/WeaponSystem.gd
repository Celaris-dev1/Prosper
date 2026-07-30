class_name WeaponSystem extends Node

@export var projectile_scene: PackedScene
@export var damage: int = 10
@export var fire_rate: float = 0.5
@export var projectile_speed: float = 600.0

var last_fire_time: float = 0.0
var owner_node: Node2D

func _ready() -> void:
	owner_node = get_parent()

func can_fire() -> bool:
	return Time.get_ticks_msec() / 1000.0 >= last_fire_time + fire_rate

func fire(direction: Vector2) -> void:
	if not can_fire():
		return
	
	last_fire_time = Time.get_ticks_msec() / 1000.0
	
	if projectile_scene:
		var projectile := projectile_scene.instantiate()
		projectile.position = owner_node.global_position
		projectile.direction = direction
		projectile.damage = damage
		get_tree().current_scene.add_child(projectile)