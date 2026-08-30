extends RefCounted

## Audio configuration constants and defaults for the game.
## Centralized here for easy tuning and consistency.

# Volume defaults (0.0 to 1.0)
const DEFAULT_MASTER_VOLUME: float = 1.0
const DEFAULT_SFX_VOLUME: float = 0.8
const DEFAULT_MUSIC_VOLUME: float = 0.6

# Fade durations (seconds)
const FADE_IN_DURATION: float = 1.0
const FADE_OUT_DURATION: float = 1.0

# Maximum concurrent SFX instances to prevent audio clutter
const MAX_CONCURRENT_SFX: int = 8

# Audio file paths (relative to project root)
const AUDIO_PATHS: Dictionary = {
	"shoot": "res://assets/audio/sfx/shoot.wav",
	"explosion": "res://assets/audio/sfx/explosion.wav",
	"pickup": "res://assets/audio/sfx/pickup.wav",
	"boss_intro": "res://assets/audio/sfx/boss_intro.wav",
	"boss_death": "res://assets/audio/sfx/boss_death.wav",
	"background_music": "res://assets/audio/music/background.ogg",
	"boss_music": "res://assets/audio/music/boss.ogg"
}

# Preload audio streams (will be loaded by AudioManager)
var sfx_streams: Dictionary = {}
var music_streams: Dictionary = {}

func _init() -> void:
	# Preload all audio streams for validation
	for path in AUDIO_PATHS.values():
		if path.get_extension() in ["wav", "ogg", "mp3"]:
			var stream = load(path)
			if stream != null:
				if path.contains("/sfx/"):
					sfx_streams[path.get_file().get_basename()] = stream
				elif path.contains("/music/"):
					music_streams[path.get_file().get_basename()] = stream