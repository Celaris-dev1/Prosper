extends RefCounted

## Manages all sound effects playback with pooling to prevent memory leaks
## Access via SFXPlayer.get_instance()

class_name SFXPlayer

const MAX_SFX_PLAYERS := 16
const SFX_POOL_SIZE := 8

var _sfx_players: Array[AudioStreamPlayer] = []
var _active_players: Array[AudioStreamPlayer] = []
var _inactive_players: Array[AudioStreamPlayer] = []

var _instance: SFXPlayer

@onready var _settings: AudioSettings = AudioSettings.get_instance()
@onready var _validator: AudioValidator = AudioValidator.new()

func _init() -> void:
	if _instance == null:
		_instance = self
		_initialize_players()

func get_instance() -> SFXPlayer:
	if _instance == null:
		_instance = SFXPlayer.new()
	return _instance

func _initialize_players() -> void:
	for i in range(SFX_POOL_SIZE):
		var player = AudioStreamPlayer.new()
		player.bus = "SFX"
		player.finished.connect(_on_player_finished.bind(player))
		_inactive_players.append(player)
		add_child(player)

func get_instance() -> SFXPlayer:
	if _instance == null:
		_instance = SFXPlayer.new()
	return _instance

func play_sfx(stream: AudioStream, pitch_variation: float = 0.0) -> bool:
	if stream == null:
		return false

	if _validator.is_valid_audio_stream(stream) == false:
		return false

	var player = _get_available_player()
	if player == null:
		return false

	player.stream = stream
	player.volume_db = _calculate_volume_db(_settings.get_volume(AudioSettings.AudioType.SFX), _settings.is_muted(AudioSettings.AudioType.SFX))
	player.pitch_scale = randf_range(1.0 - pitch_variation, 1.0 + pitch_variation) if pitch_variation > 0.0 else 1.0
	player.play()
	return true

func play_sfx_by_path(path: String, pitch_variation: float = 0.0) -> bool:
	var result = _validator.validate_audio_path(path)
	if result != AudioValidator.ValidationResult.OK:
		push_error("SFX validation failed for %s: %s" % [path, _validator.get_validation_error_message(result)])
		return false

	var stream = ResourceLoader.load(path)
	return play_sfx(stream, pitch_variation)

func stop_all() -> void:
	for player in _active_players:
		if player.playing:
			player.stop()
	_active_players.clear()
	_inactive_players = _sfx_players.duplicate()

func _get_available_player() -> AudioStreamPlayer:
	if _inactive_players.size() > 0:
		var player = _inactive_players.pop_back()
		_active_players.append(player)
		return player

	# If all players are active, find the one that's closest to finishing
	var oldest_player: AudioStreamPlayer = null
	var oldest_time: float = INF
	for player in _active_players:
		if player.playing and player.get_stream_playback().get_position() > oldest_time:
			oldest_time = player.get_stream_playback().get_position()
			oldest_player = player

	if oldest_player != null:
		oldest_player.stop()
		_active_players.erase(oldest_player)
		_inactive_players.append(oldest_player)
		return oldest_player

	return null

func _on_player_finished(player: AudioStreamPlayer) -> void:
	if _active_players.has(player):
		_active_players.erase(player)
		_inactive_players.append(player)

func _calculate_volume_db(volume: float, muted: bool) -> float:
	if muted:
		return -80.0  # Effectively silent
	return linear_to_db(volume)

func cleanup() -> void:
	stop_all()
	for player in _sfx_players:
		player.queue_free()
	_sfx_players.clear()