extends Node
class_name MusicPlayer

const AudioConfig = preload("res://scripts/audio_system/audio_config.gd")
signal music_started(track_name: String)
signal music_stopped
signal music_faded_in
signal music_faded_out

@onready var current_player: AudioStreamPlayer = null
@onready var next_player: AudioStreamPlayer = null
@onready var config: AudioConfig = null

var is_fading: bool = false
var target_volume: float = 0.0
var fade_timer: float = 0.0

func _ready():
	current_player = AudioStreamPlayer.new()
	current_player.bus = "Music"
	add_child(current_player)
	next_player = AudioStreamPlayer.new()
	next_player.bus = "Music"
	add_child(next_player)
	if config == null:
		config = AudioConfig.new()
	current_player.volume_db = linear_to_db(config.music_volume) if not config.mute_music else -80.0
	next_player.volume_db = linear_to_db(config.music_volume) if not config.mute_music else -80.0

func play_music(stream: AudioStream, fade_in: bool = true):
	if stream == null:
		push_error("Cannot play null music stream")
		return

	if not _validate_audio_stream(stream):
		push_error("Invalid music stream: %s" % stream.resource_path)
		return

	if current_player.stream == stream and current_player.playing:
		return

	if fade_in and config.fade_duration > 0:
		_fade_to_stream(stream)
	else:
		_immediate_play(stream)

func _fade_to_stream(stream: AudioStream):
	if is_fading:
		return
	is_fading = true
	next_player.stream = stream
	next_player.volume_db = -80.0
	next_player.play()
	target_volume = linear_to_db(config.music_volume) if not config.mute_music else -80.0
	fade_timer = 0.0
	_get_tree().create_timer(config.fade_duration).timeout.connect(_on_fade_complete.bind(stream))

func _on_fade_complete(stream: AudioStream):
	is_fading = false
	current_player.stop()
	current_player.stream = next_player.stream
	current_player.volume_db = next_player.volume_db
	current_player.play()
	next_player.stream = null
	emit_music_started(stream.resource_path)

func _immediate_play(stream: AudioStream):
	current_player.stream = stream
	current_player.volume_db = linear_to_db(config.music_volume) if not config.mute_music else -80.0
	current_player.play()
	emit_music_started(stream.resource_path)

func stop_music(fade_out: bool = true):
	if fade_out and config.fade_duration > 0:
		_fade_out()
	else:
		current_player.stop()
		emit_music_stopped()

func _fade_out():
	if is_fading:
		return
	is_fading = true
	fade_timer = 0.0
	var timer = _get_tree().create_timer(config.fade_duration)
	timer.timeout.connect(_on_fade_out_complete)

func _on_fade_out_complete():
	is_fading = false
	current_player.stop()
	emit_music_stopped()
	emit_music_faded_out

func _validate_audio_stream(stream: AudioStream) -> bool:
	if stream == null:
		return false
	if not stream.has_method("get_length"):
		return false
	return true

func set_config(new_config: AudioConfig):
	config = new_config
	current_player.volume_db = linear_to_db(config.music_volume) if not config.mute_music else -80.0
	next_player.volume_db = linear_to_db(config.music_volume) if not config.mute_music else -80.0

func _get_tree() -> SceneTree:
	return get_tree()

func update_volume():
	current_player.volume_db = linear_to_db(config.music_volume) if not config.mute_music else -80.0
	next_player.volume_db = linear_to_db(config.music_volume) if not config.mute_music else -80.0