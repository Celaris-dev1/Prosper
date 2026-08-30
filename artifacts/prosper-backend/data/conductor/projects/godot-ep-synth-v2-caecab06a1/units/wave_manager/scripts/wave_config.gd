extends Resource
class_name WaveConfig

@export var enemy_scenes: Array[PackedScene] = []
@export var wave_delay: float = 3.0
@export var spawn_interval: float = 1.0
@export var difficulty_scaling: float = 1.1
@export var base_enemy_count: int = 3
@export var boss_scene: PackedScene
@export var boss_trigger_wave: int = 5

func _init():
	pass