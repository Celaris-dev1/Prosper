extends Node
class_name GameManager

signal wave_started(wave_number: int)
signal wave_completed(wave_number: int)
signal player_died(score: int)
signal score_changed(new_score: int)
signal ship_selected(ship_class: String)

enum ShipClass { FRIGATE, DESTROYER, CRUISER, BATTLESHIP }
enum WeaponType { RAILGUN, PLASMA, ENERGY }

var current_wave: int = 1
var max_waves: int = 10
var score: int = 0
var active_enemies: Array[Node3D] = []
var selected_ship_class: ShipClass = ShipClass.FRIGATE
var selected_weapon: WeaponType = WeaponType.RAILGUN

var _wave_timer: float = 0.0
var _enemies_to_spawn: int = 0
var _spawn_interval: float = 2.0

func _ready() -> void:
	_initialize_game()

func _initialize_game() -> void:
	score = 0
	current_wave = 1
	active_enemies.clear()
	emit_signal("score_changed", score)
	start_wave()

func start_wave() -> void:
	wave_started.emit(current_wave)
	_enemies_to_spawn = 5 + (current_wave * 2)
	_spawn_interval = max(0.5, 2.0 - (current_wave * 0.1))
	print("Wave %d Started" % current_wave)

func spawn_enemy(enemy_scene: PackedScene, position: Vector3) -> void:
	if _enemies_to_spawn <= 0: return
	
	var enemy = enemy_scene.instantiate()
	enemy.global_position = position
	get_tree().current_scene.add_child(enemy)
	active_enemies.append(enemy)
	_enemies_to_spawn -= 1
	
	enemy.enemy_died.connect(_on_enemy_died)

func _on_enemy_died(enemy_node: Node3D) -> void:
	if enemy_node in active_enemies:
		active_enemies.erase(enemy_node)
		enemy_node.queue_free()
	
	if active_enemies.is_empty