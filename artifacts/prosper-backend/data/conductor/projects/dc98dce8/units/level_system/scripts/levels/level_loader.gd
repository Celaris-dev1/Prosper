extends Node

@onready var level_manager: LevelManager = LevelManager.new()

func _ready() -> void:
	add_child(level_manager)
	level_manager.level_completed.connect(_on_level_completed)
	level_manager.level_failed.connect(_on_level_failed)
	level_manager.portal_activated.connect(_on_portal_activated)

func load_level(level_id: int) -> bool:
	return level_manager.load_level(level_id)

func _on_level_completed(next_level: int) -> void:
	load_level(next_level)

func _on_level_failed() -> void:
	load_level(level_manager.get_current_level())

func _on_portal_activated() -> void:
	pass