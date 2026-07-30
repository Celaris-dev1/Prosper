extends Node2D

@onready var spawner_timer: Timer = $EnemySpawner
@onready var hud: Control = $HUD

var active_enemies: Array[Node2D] = []
var wave_active: bool = false

func _ready() -> void:
	GameManager.wave_started.connect(_on_wave_started)
	GameManager.game_over.connect(_on_game_over)
	spawner_timer.timeout.connect(_spawn_enemy)

func _on_wave_started(wave_num: int) -> void:
	wave_active = true
	spawner_timer.start()
	hud.update_wave(wave_num)

func _on_game_over(victory: bool) -> void:
	wave_active = false
	spawner_timer.stop()
	for enemy in active_enemies:
		enemy.queue_free()
	active_enemies.clear()
	
	if victory:
		GameManager.SaveManager.save_progression(GameManager.current_score, GameManager.current_wave, GameManager.selected_ship_class.name)
		get_tree().change_scene_to_file("res://scenes/Main.tscn")
	else:
		get_tree().change_scene_to_file("res://scenes/Main.tscn")

func spawn_wave(wave_num: int) -> void:
	# Logic handled by signal connection
	pass

func _spawn_enemy() -> void:
	if not wave_active:
		return
		
	var enemy_scene := preload("res://scenes/Enemies/EnemyShip.tscn")
	var enemy := enemy_scene.instantiate()
	
	# Random spawn position outside center
	var angle = randf() * TAU
	var radius = 600.0
	var spawn_pos = Vector2(cos(angle) * radius, sin(angle) * radius)
	enemy.position = spawn_pos
	
	add_child(enemy)
	active_enemies.append(enemy)
	
	# Connect enemy death signal
	enemy.enemy_destroyed.connect(_on_enemy_destroyed)

func _on_enemy_destroyed(enemy_node: Node2D) -> void:
	if enemy_node in active_enemies:
		active_enemies.erase(enemy_node)
		enemy_node.queue_free()
		
		if active_enemies.is_empty() and wave_active:
			GameManager.complete_wave()