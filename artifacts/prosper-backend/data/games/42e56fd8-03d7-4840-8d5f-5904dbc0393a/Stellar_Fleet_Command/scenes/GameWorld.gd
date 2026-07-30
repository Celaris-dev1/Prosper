extends Node2D

@onready var hud := $HUD
@onready var enemy_spawner := $EnemySpawner
@onready var player_spawn := $PlayerSpawn

var enemies: Array[Node2D] = []

func _ready() -> void:
	GameManager.score_updated.connect(_on_score_updated)
	GameManager.wave_started.connect(_on_wave_started)
	GameManager.game_paused.connect(_on_game_paused)
	
	enemy_spawner.timeout.connect(_spawn_enemy)
	hud.show()

func _spawn_enemy() -> void:
	if not GameManager.is_game_active:
		return
		
	var enemy_scene = preload("res://scenes/Enemies/CombatAI.tscn")
	var enemy = enemy_scene.instantiate()
	add_child(enemy)
	enemies.append(enemy)
	
	# Random spawn position near edges
	var rand_pos := Vector2(randf_range(0, 1280), randf_range(0, 720))
	enemy.position = rand_pos

func _on_score_updated(new_score: int) -> void:
	hud.update_score(new_score)

func _on_wave_started(wave: int) -> void:
	hud.update_wave(wave)

func _on_game_paused(is_paused: bool) -> void:
	if is_paused:
		hud.pause_menu.visible = true
	else:
		hud.pause_menu.visible = false

func register_enemy_death(enemy: Node2D) -> void:
	if enemy in enemies:
		enemies.erase(enemy)
		enemy.queue_free()