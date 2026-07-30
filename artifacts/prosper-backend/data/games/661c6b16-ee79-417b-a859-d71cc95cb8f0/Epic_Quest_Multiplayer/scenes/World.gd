extends Node2D

@export var npc_scene: PackedScene
@export var enemy_scene: PackedScene
@export var player_scene: PackedScene

func _ready() -> void:
	spawn_entities()

func spawn_entities() -> void:
	var npcs = [Vector2(200, 200), Vector2(400, 400)]
	for pos in npcs:
		var npc = npc_scene.instantiate()
		npc.position = pos
		add_child(npc)
	
	var enemies = [Vector2(800, 200), Vector2(1000, 400)]
	for pos in enemies:
		var enemy = enemy_scene.instantiate()
		enemy.position = pos
		add_child(enemy)

func transition_to_zone(zone_name: String) -> void:
	match zone_name:
		"combat":
			get_tree().change_scene_to_file("res://scenes/Combat/CombatScene.tscn")
		"town":
			get_tree().change_scene_to_file("res://scenes/World.tscn")