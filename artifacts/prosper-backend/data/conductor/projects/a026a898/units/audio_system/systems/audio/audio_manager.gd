extends Node

## AudioManager - Centralized audio system for the game
## Handles SFX, music, volume control, and pitch modulation

# AudioStreamPlayer nodes (assigned in _ready)
@onready var sfx_player: AudioStreamPlayer = $SFXPlayer
@onready var music_player: AudioStreamPlayer = $MusicPlayer

# Volume settings (0.0 to 1.0)
var master_volume: float = 1.0
var sfx_volume: float = 1.0
var music_volume: float = 0.8

# Cooldowns to prevent audio overlap (in seconds)
var shoot_cooldown: float = 0.1
var explosion_cooldown: float = 0.05
var last_shoot_time: float = -shoot_cooldown
var last_explosion_time: float = -explosion_cooldown

# Preloaded audio streams
var sfx_shoot: AudioStream
var sfx_explosion: AudioStream
var music_background: AudioStream

# Pitch modulation ranges
var enemy_pitch_range: Vector2 = Vector2(0.8, 1.2)

func _ready() -> void:
	# Load audio streams with fallback to silent stream
	sfx_shoot = _load_audio_stream("res://assets/audio/sfx/shoot.ogg")
	sfx_explosion = _load_audio_stream("res://assets/audio/sfx/explosion.ogg")
	music_background = _load_audio_stream("res://assets/audio/music/background.ogg")

	# Start background music
	play_music()

	# Connect volume change signals if UI exists
	if has_node("/root/Game/UI/VolumeSliders"):
		var sliders = get_node("/root/Game/UI/VolumeSliders")
		sliders.connect("master_volume_changed", _on_master_volume_changed)
		sliders.connect("sfx_volume_changed", _on_sfx_volume_changed)
		sliders.connect("music_volume_changed", _on_music_volume_changed)

func _process(delta: float) -> void:
	# Update cooldown timers
	if last_shoot_time > 0:
		last_shoot_time -= delta
	if last_explosion_time > 0:
		last_explosion_time -= delta

func _load_audio_stream(path: String) -> AudioStream:
	var stream = AudioStreamMP3.new()
	if ResourceLoader.exists(path):
		stream = load(path)
	else:
		# Fallback to silent stream
		var silent_stream = AudioStreamSilence.new()
		silent_stream.length = 0.1
		stream = silent_stream
		push_warning("Audio file not found: %s. Using silent fallback." % path)
	return stream

func play_shoot(pitch_mod: float = 1.0) -> void:
	if last_shoot_time > 0:
		return
	if sfx_shoot == null:
		return

	sfx_player.stream = sfx_shoot
	sfx_player.volume_db = linear_to_db(sfx_volume * master_volume)
	sfx_player.pitch_scale = pitch_mod
	sfx_player.play()
	last_shoot_time = shoot_cooldown

func play_explosion(pitch_mod: float = 1.0) -> void:
	if last_explosion_time > 0:
		return
	if sfx_explosion == null:
		return

	sfx_player.stream = sfx_explosion
	sfx_player.volume_db = linear_to_db(sfx_volume * master_volume)
	sfx_player.pitch_scale = pitch_mod
	sfx_player.play()
	last_explosion_time = explosion_cooldown

func play_music() -> void:
	if music_background == null:
		return

	music_player.stream = music_background
	music_player.volume_db = linear_to_db(music_volume * master_volume)
	music_player.play()
	music_player.connect("finished", _on_music_finished)

func _on_music_finished() -> void:
	# Loop background music
	play_music()

func play_pickup() -> void:
	# Reuse shoot sound with higher pitch for pickups
	play_shoot(1.5)

func play_enemy_variation() -> void:
	# Random pitch modulation for enemy variations
	var random_pitch = randf_range(enemy_pitch_range.x, enemy_pitch_range.y)
	play_shoot(random_pitch)

func set_master_volume(volume: float) -> void:
	master_volume = clamp(volume, 0.0, 1.0)
	sfx_player.volume_db = linear_to_db(sfx_volume * master_volume)
	music_player.volume_db = linear_to_db(music_volume * master_volume)

func set_sfx_volume(volume: float) -> void:
	sfx_volume = clamp(volume, 0.0, 1.0)
	sfx_player.volume_db = linear_to_db(sfx_volume * master_volume)

func set_music_volume(volume: float) -> void:
	music_volume = clamp(volume, 0.0, 1.0)
	music_player.volume_db = linear_to_db(music_volume * master_volume)

func _on_master_volume_changed(volume: float) -> void:
	set_master_volume(volume)

func _on_sfx_volume_changed(volume: float) -> void:
	set_sfx_volume(volume)

func _on_music_volume_changed(volume: float) -> void:
	set_music_volume(volume)

func stop_all() -> void:
	sfx_player.stop()
	music_player.stop()