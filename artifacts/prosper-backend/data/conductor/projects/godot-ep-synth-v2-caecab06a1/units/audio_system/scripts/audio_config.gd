extends Resource
class_name AudioConfig

@export var master_volume: float = 1.0
@export var sfx_volume: float = 1.0
@export var music_volume: float = 0.8
@export var mute_sfx: bool = false
@export var mute_music: bool = false
@export var max_overlapping_sfx: int = 8
@export var fade_duration: float = 0.5