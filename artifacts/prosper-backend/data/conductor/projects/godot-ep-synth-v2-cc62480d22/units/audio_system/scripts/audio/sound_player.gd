extends Node
class_name SoundPlayer

signal sound_played(sound_name: String)
signal sound_failed(sound_name: String, error: String)

@export var volume: float = constants.VOLUME_DEFAULT
@export var max_concurrent: int = constants.MAX_CONCURRENT_SOUNDS
@export var cooldown_ms: int = constants.SOUND_COOLDOWN_MS

var _audio_streams: Dictionary = {}
var _players: Array[AudioStreamPlayer] = []
var _last_played: Dictionary = {}  # {sound_name: last_play_time_ms}
var _active_count: int = 0

func _ready() -> void:
	for i in range(max_concurrent):
		var player = AudioStreamPlayer.new()
		player.bus = "SFX"
		add_child(player)
		_players.append(player)

func preload_sound(name: String, path: String) -> bool:
	if not ResourceLoader.exists(path):
		sound_failed.emit(name, "File not found: " + path)
		return false
	var stream = load(path)
	if stream == null:
		sound_failed.emit(name, "Invalid audio stream: " + path)
		return false
	_audio_streams[name] = stream
	return true

func play(sound_name: String) -> bool:
	if not _audio_streams.has(sound_name):
		sound_failed.emit(sound_name, "Sound not preloaded")
		return false

	var now = Time.get_ticks_msec()
	if _last_played.get(sound_name, 0) + cooldown_ms > now:
		return false  # Cooldown not expired

	# Find available player
	for player in _players:
		if not player.playing:
			_last_played[sound_name] = now
			player.stream = _audio_streams[sound_name]
			player.volume_db = linear_to_db(clamp(volume, constants.VOLUME_MIN, constants.VOLUME_MAX))
			player.play()
			sound_played.emit(sound_name)
			return true

	return false  # No available players

func stop_all() -> void:
	for player in _players:
		player.stop()

func set_volume(new_volume: float) -> void:
	volume = clamp(new_volume, constants.VOLUME_MIN, constants.VOLUME_MAX)
	for player in _players:
		if player.playing:
			player.volume_db = linear_to_db(volume)