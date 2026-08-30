extends Node
class_name AudioManager

# Audio stream players
@onready var bgm_player: AudioStreamPlayer = AudioStreamPlayer.new()
@onready var sfx_players: Array[AudioStreamPlayer] = []

# Volume controls
var master_volume: float = AudioConstants.DEFAULT_MASTER_VOLUME
var bgm_volume: float = AudioConstants.DEFAULT_BGM_VOLUME
var sfx_volume: float = AudioConstants.DEFAULT_SFX_VOLUME

# Current BGM state
var current_bgm: String = ""
var is_bgm_playing: bool = false

func _ready() -> void:
	# Initialize BGM player
	add_child(bgm_player)
	bgm_player.bus = "Music"
	_update_bgm_volume()

	# Pre-create SFX players (pool)
	for _i in range(8):
		var player = AudioStreamPlayer.new()
		player.bus = "SFX"
		add_child(player)
		sfx_players.append(player)

func _update_bgm_volume() -> void:
	bgm_player.volume_db = linear_to_db(master_volume * bgm_volume)

func _update_sfx_volume() -> void:
	for player in sfx_players:
		player.volume_db = linear_to_db(master_volume * sfx_volume)

# Public API
func play_bgm(track_name: String, fade_in: float = 0.5) -> bool:
	if not AudioConstants.AUDIO_PATHS.has(track_name):
		push_error("AudioManager: Unknown BGM track '%s'" % track_name)
		return false

	var path = AudioConstants.AUDIO_PATHS[track_name]
	if not ResourceLoader.exists(path):
		push_error("AudioManager: Missing BGM file at %s" % path)
		return false

	if current_bgm == track_name and is_bgm_playing:
		return true

	var stream = load(path)
	if stream == null:
		push_error("AudioManager: Failed to load BGM at %s" % path)
		return false

	bgm_player.stream = stream
	bgm_player.play()
	current_bgm = track_name
	is_bgm_playing = true
	return true

func stop_bgm(fade_out: float = 0.5) -> void:
	bgm_player.stop()
	is_bgm_playing = false

func play_sfx(sfx_name: String, channel_priority: AudioConstants.AudioChannel = AudioConstants.AudioChannel.SFX_SHOOT) -> bool:
	if not AudioConstants.AUDIO_PATHS.has(sfx_name):
		push_error("AudioManager: Unknown SFX '%s'" % sfx_name)
		return false

	var path = AudioConstants.AUDIO_PATHS[sfx_name]
	if not ResourceLoader.exists(path):
		# Fallback to silent track
		push_warning("AudioManager: Missing SFX file at %s, playing silent" % path)
		return true

	var stream = load(path)
	if stream == null:
		# Fallback to silent track
		push_warning("AudioManager: Failed to load SFX at %s, playing silent" % path)
		return true

	# Find available player (simple priority: first available)
	for player in sfx_players:
		if not player.playing:
			player.stream = stream
			player.play()
			return true

	# All players busy - steal lowest priority (simplified: just use first)
	# In a real implementation, you'd track priorities per player
	sfx_players[0].stream = stream
	sfx_players[0].play()
	return true

func set_master_volume(volume: float) -> void:
	master_volume = clamp(volume, 0.0, 1.0)
	_update_bgm_volume()
	_update_sfx_volume()

func set_bgm_volume(volume: float) -> void:
	bgm_volume = clamp(volume, 0.0, 1.0)
	_update_bgm_volume()

func set_sfx_volume(volume: float) -> void:
	sfx_volume = clamp(volume, 0.0, 1.0)
	_update_sfx_volume()