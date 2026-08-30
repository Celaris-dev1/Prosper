extends RefCounted

# Audio channel priorities (higher = more important)
enum AudioChannel {
	BACKGROUND = 0,
	SFX_SHOOT = 1,
	SFX_EXPLOSION = 2,
	SFX_PICKUP = 3,
}

# Default volume levels (linear scale, 0.0 to 1.0)
const DEFAULT_MASTER_VOLUME: float = 1.0
const DEFAULT_BGM_VOLUME: float = 0.7
const DEFAULT_SFX_VOLUME: float = 1.0

# Audio file paths (relative to project root)
const AUDIO_PATHS: Dictionary = {
	"background_music": "res://assets/audio/background_music.ogg",
	"shoot_sfx": "res://assets/audio/shoot_sfx.ogg",
	"explosion_sfx": "res://assets/audio/explosion_sfx.ogg",
	"pickup_sfx": "res://assets/audio/pickup_sfx.ogg",
}