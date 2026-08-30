extends Node

const AudioManager = preload("res://scripts/audio_system/audio_manager.gd")
signal sfx_triggered
signal sfx_ended
signal music_started
signal music_stopped

@onready var audio_stream_player: AudioStreamPlayer = AudioStreamPlayer.new()

var current_volume: float = 1.0
var is_playing: bool = false

func _ready() -> void:
	add_child(audio_stream_player)
	audio_stream_player.connect("finished", _on_music_finished)

func initialize() -> bool:
	if not _validate_stream_player():
		return false
	return true

func _validate_stream_player() -> bool:
	if audio_stream_player == null:
		return false
	return true

func play(path: String) -> bool:
	if not _load_stream(path):
		return false

	if is_playing:
		stop()

	audio_stream_player.volume_db = linear_to_db(current_volume)
	audio_stream_player.play()
	is_playing = true
	music_started.emit()
	return true

func stop() -> void:
	if not is_playing:
		return

	audio_stream_player.stop()
	is_playing = false
	music_stopped.emit()

func set_volume(volume: float) -> void:
	current_volume = clamp(volume, 0.0, 1.0)
	if audio_stream_player.playing:
		audio_stream_player.volume_db = linear_to_db(current_volume)

func _load_stream(path: String) -> bool:
	if not AudioManager.new().validate_audio_path(path):
		# Fallback to silent stream
		var silent_stream: AudioStream = AudioStreamSilence.new()
		audio_stream_player.stream = silent_stream
		return true

	var stream: AudioStream = load(path)
	if stream == null:
		# Fallback to silent stream if file missing
		stream = AudioStreamSilence.new()

	audio_stream_player.stream = stream
	return stream != null

func _on_music_finished() -> void:
	is_playing = false
	music_stopped.emit()