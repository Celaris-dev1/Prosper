extends RefCounted
class_name BackgroundMusic

# Background Music Manager
# Handles loading, playing, stopping, and fading of background music tracks

signal music_started(track_name: String)
signal music_stopped
signal music_faded_in
signal music_faded_out
signal track_changed(old_track: String, new_track: String)

@onready var audio_stream_player: AudioStreamPlayer = AudioStreamPlayer.new()
@onready var fade_timer: Timer = Timer.new()

var current_track: String = ""
var is_playing: bool = false
var is_fading: bool = false
var target_volume_db: float = constants.DEFAULT_MUSIC_VOLUME
var fade_direction: int = 0  # -1 for fade out, 1 for fade in
var fade_start_volume: float = 0.0
var fade_duration: float = constants.FADE_IN_DURATION

const constants := preload("res://systems/audio_system/constants.gd")

func _init():
	audio_stream_player.bus = constants.BUS_MUSIC
	audio_stream_player.volume_db = constants.MIN_VOLUME_DB
	audio_stream_player.autoplay = false
	add_child(audio_stream_player)
	add_child(fade_timer)
	fade_timer.timeout.connect(_on_fade_timer_timeout)

func play(track_path: String, fade_in: bool = true) -> bool:
	if not _validate_audio_file(track_path):
		return false

	var stream = load(track_path)
	if stream == null:
		push_error(constants.ERR_INVALID_AUDIO_STREAM + track_path)
		return false

	if not stream is AudioStream:
		push_error(constants.ERR_INVALID_AUDIO_STREAM + track_path)
		return false

	if current_track == track_path and is_playing:
		return true

	var old_track = current_track
	current_track = track_path
	audio_stream_player.stream = stream

	if fade_in:
		_fade_in()
	else:
		audio_stream_player.volume_db = target_volume_db
		audio_stream_player.play()
		is_playing = true
		music_started.emit(track_path)

	if old_track != "":
		track_changed.emit(old_track, track_path)

	return true

func stop(fade_out: bool = true) -> void:
	if not is_playing:
		return

	if fade_out:
		_fade_out()
	else:
		audio_stream_player.stop()
		is_playing = false
		music_stopped.emit()

func pause() -> void:
	if is_playing:
		audio_stream_player.pause()
		is_playing = false

func resume() -> void:
	if not is_playing and audio_stream_player.stream != null:
		audio_stream_player.play()
		is_playing = true

func set_volume_db(volume_db: float) -> void:
	volume_db = clamp(volume_db, constants.MIN_VOLUME_DB, constants.MAX_VOLUME_DB)
	target_volume_db = volume_db
	if not is_fading:
		audio_stream_player.volume_db = volume_db

func get_volume_db() -> float:
	return target_volume_db

func crossfade_to(track_path: String, duration: float = constants.CROSSFADE_DURATION) -> bool:
	if not _validate_audio_file(track_path):
		return false

	var stream = load(track_path)
	if stream == null or not stream is AudioStream:
		return false

	if current_track == track_path:
		return true

	# Start fading out current track
	fade_duration = duration
	_fade_out(true)  # true = crossfade mode

	# Preload the new track
	var new_player = AudioStreamPlayer.new()
	new_player.stream = stream
	new_player.bus = constants.BUS_MUSIC
	new_player.volume_db = constants.MIN_VOLUME_DB
	new_player.autoplay = false
	add_child(new_player)

	# Start fading in new track after a small delay
	var crossfade_timer = Timer.new()
	crossfade_timer.wait_time = 0.1
	crossfade_timer.timeout.connect(func():
		_current_track = track_path
		_new_player.play()
		_fade_in(new_player, duration - 0.1)
	)
	add_child(crossfade_timer)
	crossfade_timer.start()

	return true

func _fade_in(player: AudioStreamPlayer = null, duration: float = -1.0) -> void:
	var target_player = player if player != null else audio_stream_player
	fade_duration = duration if duration > 0 else constants.FADE_IN_DURATION

	fade_direction = 1
	fade_start_volume = constants.MIN_VOLUME_DB
	is_fading = true

	fade_timer.wait_time = 0.05
	fade_timer.start()
	target_player.play()
	is_playing = true

func _fade_out(crossfade: bool = false) -> void:
	fade_direction = -1
	fade_start_volume = audio_stream_player.volume_db
	is_fading = true

	fade_timer.wait_time = 0.05
	fade_timer.start()

func _on_fade_timer_timeout() -> void:
	var player = audio_stream_player
	var current_volume = player.volume_db
	var step = (target_volume_db - fade_start_volume) / (fade_duration / 0.05) * fade_direction

	current_volume += step
	current_volume = clamp(current_volume, constants.MIN_VOLUME_DB, target_volume_db)
	player.volume_db = current_volume

	if (fade_direction == 1 and current_volume >= target_volume_db - 0.1) or \
	   (fade_direction == -1 and current_volume <= constants.MIN_VOLUME_DB + 0.1):
		player.volume_db = target_volume_db if fade_direction == 1 else constants.MIN_VOLUME_DB
		fade_timer.stop()
		is_fading = false

		if fade_direction == 1:
			music_faded_in.emit()
		else:
			player.stop()
			is_playing = false
			music_faded_out.emit()
			if fade_direction == -1:
				music_stopped.emit()
	else:
		fade_timer.start()

func _validate_audio_file(path: String) -> bool:
	if not ResourceLoader.exists(path):
		push_error(constants.ERR_AUDIO_FILE_NOT_FOUND + path)
		return false
	return true

func cleanup() -> void:
	queue_free()