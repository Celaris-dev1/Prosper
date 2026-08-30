extends Node
class_name MusicPlayer

signal music_started
signal music_stopped
signal music_faded_in
signal music_faded_out

@export var volume: float = constants.MUSIC_VOLUME
@export var fade_duration: float = constants.MUSIC_FADE_DURATION

var _player: AudioStreamPlayer
var _target_volume: float = 0.0
var _current_volume: float = 0.0
var _fading: bool = false
var _stream: AudioStream

func _ready() -> void:
	_player = AudioStreamPlayer.new()
	_player.bus = "Music"
	add_child(_player)
	_player.volume_db = linear_to_db(0.0)  # Start silent

func preload_music(path: String) -> bool:
	if not ResourceLoader.exists(path):
		return false
	_stream = load(path)
	if _stream == null:
		return false
	_player.stream = _stream
	return true

func play() -> void:
	if _player.playing:
		return
	_player.play()
	_fade_to(volume, true)

func stop() -> void:
	_fade_to(0.0, false)

func _fade_to(target: float, emit_start: bool) -> void:
	_target_volume = clamp(target, constants.VOLUME_MIN, constants.VOLUME_MAX)
	_fading = true
	if emit_start:
		music_started.emit()

func _process(delta: float) -> void:
	if not _fading:
		return

	_current_volume = move_toward(_current_volume, _target_volume, delta / fade_duration)
	_player.volume_db = linear_to_db(_current_volume)

	if abs(_current_volume - _target_volume) < 0.01:
		_current_volume = _target_volume
		_fading = false
		if _current_volume <= 0.0:
			_player.stop()
			music_stopped.emit()
		else:
			music_faded_in.emit()

func set_volume(new_volume: float) -> void:
	volume = clamp(new_volume, constants.VOLUME_MIN, constants.VOLUME_MAX)
	if _fading:
		_target_volume = volume
	else:
		_player.volume_db = linear_to_db(volume)