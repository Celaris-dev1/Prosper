extends Node

enum GameState { WAITING, PLAYING, GAME_OVER }

var game_state: GameState = GameState.WAITING
var current_wave: int = 1
var score: int = 0
var active_enemies: Array[Node] = []

func _ready():
	get_tree().root.connect("tree_entered", _on_tree_entered)

func _on_tree_entered():
	var player_added = get_tree().get_nodes_in_group("players").filter(func(p): return p.has_method("on_player_join"))
	for player in player_added:
		player.on_player_join()
	
	await get_tree().create_timer(Config.WAIT_TIME_BEFORE_ROUND).timeout
	start_round()

func start_round():
	if game_state == GameState.PLAYING:
		return
	
	game_state = GameState.PLAYING
	current_wave = 1
	score = 0
	
	GameEvents.round_started.emit(current_wave)
	spawn_wave(current_wave)

func spawn_wave(wave_number: int) -> void:
	var enemy_count = Config.ENEMY_SPAWN_BASE + (wave_number * Config.ENEMY_SCALING)
	for i in range(enemy_count):
		await get_tree().create_timer(0.5).timeout
		var enemy = create_enemy()
		if enemy:
			active_enemies.append(enemy)

func create_enemy() -> Node:
	var enemy_scene = load("res://scenes/enemy.tscn")
	var enemy = enemy_scene.instantiate()
	enemy.position = Vector3(randf_range(-50, 50), 0, randf_range(-50, 50))
	get_tree().current_scene.add_child(enemy)
	return enemy

func on_player_join():
	pass

func on_player_leave():
	pass