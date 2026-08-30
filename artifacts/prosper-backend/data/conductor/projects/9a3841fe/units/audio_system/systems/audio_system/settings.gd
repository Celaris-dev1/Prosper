extends RefCounted

## Audio settings singleton for volume and mute controls
## Access via AudioSettings.get_instance()

class_name AudioSettings

enum AudioType { SFX, MUSIC }

var _sfx_volume: float = 1.0
var _music_volume: float = 0.8
var _sfx_muted: bool = false
var _music_muted: bool = false

var _instance: AudioSettings

func _init() -> void:
	if _instance == null:
		_instance = self

@onready var _audio_manager: AudioManager = AudioManager.get_instance()

func get_instance() -> AudioSettings:
	if _instance == null:
		_instance = AudioSettings.new()
	return _instance

# Volume getters/setters (0.0 - 1.0)
func get_sfx_volume() -> float: return _sfx_volume
func set_sfx_volume(volume: float) -> void:
	_sfx_volume = clamp(volume, 0.0, 1.0)
	_audio_manager.update_sfx_volume()

func get_music_volume() -> float: return _music_volume
func set_music_volume(volume: float) -> void:
	_music_volume = clamp(volume, 0.0, 1.0)
	_audio_manager.update_music_volume()

# Mute getters/setters
func is_sfx_muted() -> bool: return _sfx_muted
func set_sfx_muted(muted: bool) -> void:
	_sfx_muted = muted
	_audio_manager.update_sfx_volume()

func is_music_muted() -> bool: return _music_muted
func set_music_muted(muted: bool) -> void:
	_music_muted = muted
	_audio_manager.update_music_volume()

func get_volume(audio_type: AudioType) -> float:
	match audio_type:
		AudioType.SFX: return _sfx_volume
		AudioType.MUSIC: return _music_volume
	return 1.0

func is_muted(audio_type: AudioType) -> bool:
	match audio_type:
		AudioType.SFX: return _sfx_muted
		AudioType.MUSIC: return _music_muted
	return false