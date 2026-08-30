extends Node
class_name SFXPlayer

## Handles all sound effect playback with instance pooling to prevent
## audio clutter from overlapping sounds.

signal sfx_played(sfx_name: String)

@export var max_concurrent: int = AudioConfig.MAX_CONCURRENT_SFX
@export var volume: float = 1.0
@export var muted: bool = false

var audio_streams: Dictionary
var active_players: Array[AudioStreamPlayer] = []

func _ready() -> void:
	audio_streams = AudioConfig.new().sfx_streams
	_prewarm_pool()

func _prewarm_pool() -> void:
	for i in range(max_concurrent):
		var player = AudioStreamPlayer.new()
		player.bus = "SFX"
		add_child(player)
		active_players.append(player)

func play(sfx_name: String, volume_multiplier: float = 1.0) -> void:
	if muted or not audio_streams.has(sfx_name):
		return

	# Find an available player
	for player in active_players:
		if not player.playing:
			_player_play_sfx(player, sfx_name, volume_multiplier)
			return

	# If all players are busy, use the oldest one (simple override strategy)
	if active_players.size() > 0:
		var oldest_player = active_players[0]
		oldest_player.stop()
		_player_play_sfx(oldest_player, sfx_name, volume_multiplier)

func _player_play_sfx(player: AudioStreamPlayer, sfx_name: String, volume_multiplier: float) -> void:
	player.stream = audio_streams[sfx_name]
	player.volume_db = linear_to_db(volume * volume_multiplier)
	player.play()
	sfx_played.emit(sfx_name)

func set_volume(new_volume: float) -> void:
	volume = clamp(new_volume, 0.0, 1.0)
	for player in active_players:
		if player.playing:
			player.volume_db = linear_to_db(volume)

func set_muted(new_muted: bool) -> void:
	muted = new_muted
	for player in active_players:
		player.mute = muted