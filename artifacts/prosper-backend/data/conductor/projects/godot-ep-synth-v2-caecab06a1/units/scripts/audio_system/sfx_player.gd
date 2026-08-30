extends Node

class_name SFXPlayer

signal sfx_played(sound_name: String)
signal sfx_failed(sound_name: String, error: String)

@export var volume_db: float = 0.0
@export var max_polyphony: int = 8
@export var fade_in_duration: float = 0.1
@export var fade_out_duration: float = 0.1

var audio_streams: Dictionary = {}
var active_players: Array[AudioStreamPlayer] = []
var muted: bool = false
var audio_manager: AudioManager

func _ready() -> void:
	audio_manager = get_parent() as AudioManager
	_process_active_players()

func _process(_delta: float) -> void:
	_process_active_players()

func _process_active_players() -> void:
	for player in active_players:
		if not player.playing:
			player.queue_free()
			active_players.erase(player)

func register_stream(name: String, stream: AudioStream) -> void:
	audio_streams[name] = stream

func play(sound_name: String, pitch_variation: float = 0.0) -> bool:
	if muted or not audio_streams.has(sound_name):
		return false

	if active_players.size() >= max_polyphony:
		_stop_oldest_player()

	var player = _create_player(sound_name)
	if player == null:
		return false

	active_players.append(player)
	add_child(player)
	_player_fade_in(player)
	return true

func stop_all() -> void:
	for player in active_players:
		_player_fade_out(player)
	active_players.clear()

func set_muted(value: bool) -> void:
	muted = value
	if muted:
		stop_all()

func set_volume_db(value: float) -> void:
	volume_db = value
	for player in active_players:
		player.volume_db = value

func _create_player(sound_name: String) -> AudioStreamPlayer:
	var player = AudioStreamPlayer.new()
	player.stream = audio_streams[sound_name]
	player.volume_db = volume_db
	player.pitch_scale = randf_range(1.0 - pitch_variation, 1.0 + pitch_variation) if pitch_variation > 0 else 1.0
	player.bus = "SFX"
	return player

func _stop_oldest_player() -> void:
	if active_players.is_empty():
		return
	var oldest = active_players[0]
	_player_fade_out(oldest)
	active_players.erase(oldest)

func _player_fade_in(player: AudioStreamPlayer) -> void:
	player.volume_db = -80.0
	player.play()
	var tween = create_tween()
	tween.tween_property(player, "volume_db", volume_db, fade_in_duration)
	tween.play()
	emit_signal("sfx_played", player.stream.resource_name.get_file().get_basename())

func _player_fade_out(player: AudioStreamPlayer) -> void:
	var tween = create_tween()
	tween.tween_property(player, "volume_db", -80.0, fade_out_duration)
	tween.tween_callback(player, "stop")
	tween.play()