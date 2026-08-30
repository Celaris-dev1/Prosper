extends Node

@export var initial_level: int = 1

@onready var level_manager: LevelManager = $LevelManager

func _ready():
	load_initial_level()

func load_initial_level():
	if level_manager:
		level_manager.load_level(initial_level)
	else:
		push_error("LevelManager node not found!")