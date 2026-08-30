extends Node

signal level_completed(level_number: int)
signal level_failed
signal portal_activated

@export var current_level: int = 1
@export var total_levels: int = 3
@export var portal_activation_delay: float = 1.0

@onready var portal: Area2D = $Portal
@onready var portal_animation: AnimationPlayer = $Portal/AnimationPlayer

var portal_timer: float = 0.0
var portal_ready: bool = false
var level_scene_paths: Array = [
	"res://scenes/levels/level_1.tscn",
	"res://scenes/levels/level_2.tscn",
	"res://scenes/levels/level_3.tscn"
]

func _ready():
	_setup_portal()
	portal_ready = false

func _setup_portal():
	if portal:
		portal.body_entered.connect(_on_portal_body_entered)
		if portal_animation:
			portal_animation.play("deactivate")

func _process(delta: float):
	if portal_ready:
		portal_timer += delta
		if portal_timer >= portal_activation_delay:
			portal_ready = false
			portal_timer = 0.0
			portal_activated.emit()

func _on_portal_body_entered(body: Node2D):
	if body.is_in_group("player") and not portal_ready:
		portal_ready = true
		portal_timer = 0.0
		if portal_animation:
			portal_animation.play("activate")

func load_level(level_number: int) -> bool:
	if level_number < 1 or level_number > total_levels:
		return false

	current_level = level_number
	var scene_path = level_scene_paths[level_number - 1]
	if ResourceLoader.exists(scene_path):
		var level_scene = load(scene_path)
		if level_scene:
			get_tree().change_scene_to_packed(level_scene)
			return true
		else:
			push_error("Failed to load level scene: %s" % scene_path)
			return false
	else:
		push_error("Level file not found: %s" % scene_path)
		return false

func go_to_next_level():
	if current_level < total_levels:
		load_level(current_level + 1)
	else:
		level_completed.emit(current_level)

func restart_current_level():
	load_level(current_level)

func _on_player_died():
	level_failed.emit()
	restart_current_level()