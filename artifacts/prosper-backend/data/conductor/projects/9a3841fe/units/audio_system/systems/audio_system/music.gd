extends RefCounted

## Manages background music streaming with crossfade support and cleanup.

signal music_started(track_name: String)
signal music_stopped()
signal music_failed(track_name: String, reason: String)

var _music_player: AudioStreamPlayer = null
var _next_player: AudioStreamPlayer = null
var _current_stream: AudioStream = null
var _next_stream: AudioStream = null
var _settings: Node = null
var _crossfade_duration: float = 1.0
var _is_fading: bool = false

func _init(settings: Node) -> void:
	_settings = settings
	_music_player = AudioStreamPlayer.new()
	_music_player.bus = "Music"
	_next_player = AudioStreamPlayer.new()
	_next_player.bus = "Music"
	_next_player.volume_db = -80.0  # Start silent

func play(track_name: String, path: String, fade_in: bool = true) -> bool:
	var stream: AudioStream = ResourceLoader.load(path)
	if stream == null:
		emit_signal("music_failed", track_name, "Invalid or missing audio file")
		return false

	if _music_player.playing and fade_in:
		_crossfade_to(stream, track_name)
	else:
		_play_immediate(stream, track_name)
	return true

func _play_immediate(stream: AudioStream, track_name: String) -> void:
	_stop_current()
	_current_stream = stream
	_music_player.stream = stream
	_apply_volume(_music_player)
	_music_player.play()
	emit_signal("music_started", track_name)

func _crossfade_to(stream: AudioStream, track_name: String) -> void:
	if _is_fading:
		return
	_is_fading = true
	_next_stream = stream
	_next_player.stream = stream
	_next_player.volume_db = -80.0
	_next_player.play()

	var fade_timer: SceneTreeTimer = get_tree().create_timer(_crossfade_duration)
	fade_timer.timeout.connect(_on_crossfade_complete.bind(track_name))

func _on_crossfade_complete(track_name: String) -> void:
	_is_fading = false
	_stop_current()
	_current_stream = _next_stream
	_next_stream = null
	_swap_players()
	_apply_volume(_music_player)
	emit_signal("music_started", track_name)

func _swap_players() -> void:
	var temp: AudioStreamPlayer = _music_player
	_music_player = _next_player
	_next_player = temp
	_next_player.volume_db = -80.0

func _stop_current() -> void:
	if _music_player.playing:
		_music_player.stop()
		_music_player.stream = null
	if _current_stream != null:
		_current_stream = null

func stop(fade_out: bool = true) -> void:
	if not _music_player.playing:
		return
	if fade_out:
		var fade_timer: SceneTreeTimer = get_tree().create_timer(_crossfade_duration)
		fade_timer.timeout.connect(_on_fade_out_complete)
		var start_db: float = _music_player.volume_db
		var target_db: float = -80.0
		var elapsed: float = 0.0
		fade_timer.wait_time = 0.05
		fade_timer.timeout.connect(func():
			elapsed += 0.05
			var progress: float = min(elapsed / _crossfade_duration, 1.0)
			_music_player.volume_db = lerp(start_db, target_db, progress)
			if progress < 1.0:
				return OK
			_on_fade_out_complete()
			return FAILED
		)
	else:
		_stop_current()
		emit_signal("music_stopped")

func _on_fade_out_complete() -> void:
	_stop_current()
	emit_signal("music_stopped")

func _apply_volume(player: AudioStreamPlayer) -> void:
	if _settings == null:
		return
	var settings_node: Node = _settings
	if settings_node.has_method("get_music_volume"):
		var volume: float = settings_node.call("get_music_volume")
		if settings_node.get("music_muted"):
			volume = 0.0
		player.volume_db = linear_to_db(volume)
	else:
		player.volume_db = 0.0

func cleanup() -> void:
	stop(false)
	if _music_player != null:
		_music_player.queue_free()
	if _next_player != null:
		_next_player.queue_free()
	_current_stream = null
	_next_stream = null