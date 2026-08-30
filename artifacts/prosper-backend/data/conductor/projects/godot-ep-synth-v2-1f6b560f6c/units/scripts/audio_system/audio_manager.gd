extends Node
class_name AudioManager

## Central audio manager that coordinates SFX and music players.
## Handles global volume, mute states, and audio validation.

const SFXPlayer = preload("res://scripts/audio_system/sfx_player.gd")
signal audio_initialized
signal audio_error(error_message: String)

@export var master_volume: float = AudioConfig.DEFAULT_MASTER_VOLUME
@export var sfx_volume: float = AudioConfig.DEFAULT_SFX_VOLUME
@export var music_volume: float = AudioConfig.DEFAULT_MUSIC_VOLUME

@export var master_muted: bool = false
@export var sfx_muted: bool = false
@export var music_muted: bool = false

var sfx_player: SFXPlayer
var music_player: MusicPlayer
var config: AudioConfig

func _ready() -> void:
	_init_audio_system()

func _init_audio_system() -> void:
	config = AudioConfig.new()
	_add_child_nodes()
	_validate_audio_files()
	_connect_signals()
	audio_initialized.emit()

func _add_child_nodes() -> void:
	sfx_player = SFXPlayer.new()
	music_player = MusicPlayer.new()
	add_child(sfx_player)
	add_child(music_player)

func _validate_audio_files() -> void:
	for path in config.AUDIO_PATHS.values():
		if not ResourceLoader.exists(path):
			audio_error.emit("Missing audio file: %s" % path)

func _connect_signals() -> void:
	sfx_player.connect("sfx_played", _on_sfx_played)
	music_player.connect("music_started", _on_music_started)
	music_player.connect("music_stopped", _on_music_stopped)

func _on_sfx_played(sfx_name: String) -> void:
	pass # Can be extended for analytics or debugging

func _on_music_started(music_name: String) -> void:
	pass

func _on_music_stopped() -> void:
	pass

## Public API

func play_sfx(sfx_name: String) -> void:
	if sfx_muted or master_muted:
		return
	sfx_player.play(sfx_name, sfx_volume * master_volume)

func play_music(music_name: String, fade_in: bool = true) -> void:
	if music_muted or master_muted:
		return
	music_player.play(music_name, music_volume * master_volume, fade_in)

func stop_music(fade_out: bool = true) -> void:
	music_player.stop(fade_out)

func set_master_volume(volume: float) -> void:
	master_volume = clamp(volume, 0.0, 1.0)
	sfx_player.set_volume(sfx_volume * master_volume)
	music_player.set_volume(music_volume * master_volume)

func set_sfx_volume(volume: float) -> void:
	sfx_volume = clamp(volume, 0.0, 1.0)
	sfx_player.set_volume(sfx_volume * master_volume)

func set_music_volume(volume: float) -> void:
	music_volume = clamp(volume, 0.0, 1.0)
	music_player.set_volume(music_volume * master_volume)

func toggle_master_mute() -> void:
	master_muted = not master_muted
	sfx_player.set_muted(master_muted or sfx_muted)
	music_player.set_muted(master_muted or music_muted)

func toggle_sfx_mute() -> void:
	sfx_muted = not sfx_muted
	sfx_player.set_muted(master_muted or sfx_muted)

func toggle_music_mute() -> void:
	music_muted = not music_muted
	music_player.set_muted(master_muted or music_muted)