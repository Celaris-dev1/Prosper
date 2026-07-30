extends Node2D

@onready var player_spawn: Marker2D = $PlayerSpawn
@onready var hud: CanvasLayer = $HUD

var player: CharacterBody2D = null
var enemies: Array[Node2D] = []

func _ready() -> void:
	GameManager.wave_started.connect(_on_wave_started)
	GameManager.game_paused.connect(_on_game_paused)
	hud.score_label.text = str(GameManager.score)
	hud.level_label.text = str(GameManager.player_level)
	spawn_player()

func spawn_player() -> void:
	var player_scene = preload("res://scenes/Ships/PlayerShip.tscn")
	player = player_scene.instantiate()
	player.position = player_spawn.position
	add_child(player)
	hud.set_player_node(player)

func spawn_enemy() -> void:
	var enemy_scene = preload("res://scenes/Ships/EnemyShip.tscn")
	var enemy = enemy_scene.instantiate()
	
	# Random spawn position away from player
	var rand_pos = Vector2(randf_range(800, 1200), randf_range(0, 720))
	enemy.position = rand_pos
	add_child(enemy)
	enemies.append(enemy)

func _on_wave_started(wave_num: int) -> void:
	hud.wave_label.text = "WAVE " + str(wave_num)
	var count = GameManager.enemies_remaining_this_wave
	for i in range(count):
		await get_tree().create_timer(1.0).timeout
		spawn_enemy()

func _on_game_paused(paused: bool) -> void:
	pass

func _process(_delta: float) -> void:
	if GameManager.current_wave > GameManager.max_waves:
		GameManager.game_over()