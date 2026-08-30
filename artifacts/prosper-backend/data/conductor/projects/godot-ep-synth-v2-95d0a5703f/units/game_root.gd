extends Node2D
class_name GameRoot

# Deterministically assembled by core/godot_wirer (Prosper).
# Only instantiates components the emitted scripts themselves provide.

var _spawn_timer: Timer
var _player: Node2D

func _ready() -> void:
	_boot_player()
	_boot_spawner()
	_boot_hud()

func _boot_player() -> void:
	_player = Node2D.new()
	_player.name = "Player"
	var move_script: GDScript = load('res://scripts/player_controller/player_movement.gd')
	if move_script:
		var move_node := Node2D.new()
		move_node.name = "PlayerMovementNode"
		move_node.set_script(move_script)
		_player.add_child(move_node)
	add_child(_player)

func _boot_spawner() -> void:
	_spawn_timer = Timer.new()
	_spawn_timer.wait_time = 1.5
	_spawn_timer.timeout.connect(_spawn_enemy)
	add_child(_spawn_timer)
	_spawn_timer.start()

func _spawn_enemy() -> void:
	var enemy_script = load('res://scripts/enemy_system/enemy.gd')
	if not enemy_script:
		return
	var e = enemy_script.new()
	if e == null or not is_instance_of(e, Node):
		return
	e.position = Vector2(randf_range(32, 928), 40)
	add_child(e)

func _boot_hud() -> void:
	pass  # no HUD unit emitted

