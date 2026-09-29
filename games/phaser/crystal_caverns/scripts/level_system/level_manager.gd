extends Node
# Autoload singleton for level management

const LevelConstants = preload("res://scripts/level_system/level_constants.gd")
signal gem_collected(gem_id: int, total: int, collected: int)
signal level_completed(level_id: String)
signal player_died()

const DEFAULT_LEVEL := LevelConstants.DEFAULT_LEVEL
const LEVEL_PATHS := LevelConstants.LEVEL_PATHS

var current_level_id: String = ""
var current_level_node: Node = null
var gems_total: int = 0
var gems_collected: int = 0
var exit_door: Area2D = null
var player_spawn: Marker2D = null
var _is_restarting := false

func _ready():
	# Connect to player death? We'll handle via signals from player.
	pass

func load_level(level_id: String) -> bool:
	if not LEVEL_PATHS.has(level_id):
		push_error("Unknown level: " + level_id)
		return false
	var path: String = LEVEL_PATHS[level_id]
	if not ResourceLoader.exists(path):
		push_error("Level file missing: " + path)
		return false
	# Unload current level
	if current_level_node:
		current_level_node.queue_free()
		current_level_node = null
	var scene: PackedScene = load(path)
	if scene == null:
		push_error("Failed to load scene: " + path)
		return false
	current_level_node = scene.instantiate()
	get_tree().current_scene.add_child(current_level_node)
	current_level_id = level_id
	# Find gems and exit
	gems_total = 0
	gems_collected = 0
	var gems := current_level_node.find_children("*", "Area2D", true, false)
	for gem in gems:
		if gem.is_in_group("gems"):
			gems_total += 1
			gem.body_entered.connect(_on_gem_body_entered.bind(gem))
	exit_door = current_level_node.find_child("ExitDoor", true, false)
	if exit_door:
		exit_door.body_entered.connect(_on_exit_body_entered)
	player_spawn = current_level_node.find_child("PlayerSpawn", true, false)
	# Find kill zones
	var kill_zones := current_level_node.find_children("*", "Area2D", true, false)
	for zone in kill_zones:
		if zone.is_in_group("kill_zone"):
			zone.body_entered.connect(_on_kill_zone_body_entered)
	return true

func restart_level():
	if current_level_id != "":
		load_level(current_level_id)

func _on_gem_body_entered(body: Node, gem: Area2D):
	if body.is_in_group("player"):
		if not gem.is_queued_for_deletion():
			gem.queue_free()
			gems_collected += 1
			gem_collected.emit(gem.get_instance_id(), gems_total, gems_collected)
			# Optionally check if all gems collected
			if gems_collected >= gems_total:
				# Could activate exit door visual
				pass

func _on_exit_body_entered(body: Node):
	if body.is_in_group("player"):
		if gems_collected >= gems_total:
			level_completed.emit(current_level_id)
		else:
			# Maybe show message
			pass

func _on_kill_zone_body_entered(body: Node):
	if body.is_in_group("player"):
		handle_player_death()

func handle_player_death():
	if _is_restarting:
		return
	_is_restarting = true
	# Reset progress
	gems_collected = 0
	# Reload level
	restart_level()
	player_died.emit()
	_is_restarting = false