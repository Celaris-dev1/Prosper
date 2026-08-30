extends Node

# Main audio manager that coordinates music and SFX players
# Handles volume ducking and global audio settings

const AudioConstants = preload("res://scripts/audio_system/audio_constants.gd")
const MusicPlayer = preload("res://scripts/audio_system/music_player.gd")
signal audio_initialized
signal audio_error(message: String)

@onready var music_player: MusicPlayer = MusicPlayer.new()
@onready var sfx_player: SFXPlayer = SFXPlayer.new()

var master_volume: float = AudioConstants.MASTER_VOLUME
var music_volume: float = AudioConstants.MUSIC_VOLUME
var sfx_volume: float = AudioConstants.SFX_VOLUME
var is_ducking_active: bool = false
var current_ducking_volume: float = 1.0

func _ready() -> void:
	_add_siblings()
	_connect_signals()
	initialize_audio()

func _add_siblings() -> void:
	add_child(music_player)
	add_child(sfx_player)

func _connect_signals() -> void:
	music_player.connect("sfx_triggered", _on_sfx_triggered)
	music_player.connect("sfx_ended", _on_sfx_ended)
	sfx_player.connect("sfx_playback_started", _on_sfx_playback_started)
	sfx_player.connect("sfx_playback_ended", _on_sfx_playback_ended)

func initialize_audio() -> void:
	var success: bool = true
	if not music_player.initialize():
		success = false
		push_error("Music player failed to initialize")
	if not sfx_player.initialize():
		success = false
		push_error("SFX player failed to initialize")

	if success:
		audio_initialized.emit()
	else:
		audio_error.emit("One or more audio components failed to initialize")

func _on_sfx_triggered() -> void:
	_start_ducking()

func _on_sfx_ended() -> void:
	_stop_ducking()

func _on_sfx_playback_started() -> void:
	_start_ducking()

func _on_sfx_playback_ended() -> void:
	_stop_ducking()

func _start_ducking() -> void:
	if is_ducking_active:
		return

	is_ducking_active = true
	current_ducking_volume = music_volume
	var target_volume: float = max(0.0, music_volume - AudioConstants.DUCKING_REDUCTION)
	var tween: Tween = create_tween()
	tween.tween_property(
		self,
		"music_volume",
		target_volume,
		AudioConstants.DUCKING_FADE_TIME
	)
	music_player.set_volume(music_volume)

func _stop_ducking() -> void:
	if not is_ducking_active:
		return

	is_ducking_active = false
	var tween: Tween = create_tween()
	tween.tween_property(
		self,
		"music_volume",
		current_ducking_volume,
		AudioConstants.DUCKING_FADE_TIME
	)
	music_player.set_volume(music_volume)

# Public API
func play_music(path: String = AudioConstants.DEFAULT_MUSIC_PATH) -> bool:
	return music_player.play(path)

func stop_music() -> void:
	music_player.stop()

func play_sfx(path: String, pitch_variation: float = 0.0) -> bool:
	return sfx_player.play(path, pitch_variation)

func stop_all_sfx() -> void:
	sfx_player.stop_all()

func set_master_volume(volume: float) -> void:
	master_volume = clamp(volume, 0.0, 1.0)
	music_player.set_volume(music_volume * master_volume)
	sfx_player.set_volume(sfx_volume * master_volume)

func set_music_volume(volume: float) -> void:
	music_volume = clamp(volume, 0.0, 1.0)
	music_player.set_volume(music_volume * master_volume)

func set_sfx_volume(volume: float) -> void:
	sfx_volume = clamp(volume, 0.0, 1.0)
	sfx_player.set_volume(sfx_volume * master_volume)

func get_master_volume() -> float:
	return master_volume

func get_music_volume() -> float:
	return music_volume

func get_sfx_volume() -> float:
	return sfx_volume

func validate_audio_path(path: String) -> bool:
	if path.is_empty():
		return false
	var ext: String = path.get_extension().to_lower()
	return ext in AudioConstants.VALID_AUDIO_EXTENSIONS