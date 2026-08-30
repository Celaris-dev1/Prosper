extends RefCounted

# Audio volume ranges (0.0 to 1.0)
const VOLUME_MIN: float = 0.0
const VOLUME_MAX: float = 1.0
const VOLUME_DEFAULT: float = 0.7

# Audio file paths (relative to project root)
const PATH_MUSIC_THEME: String = "res://assets/audio/theme.ogg"
const PATH_SFX_SHOOT: String = "res://assets/audio/shoot.ogg"
const PATH_SFX_EXPLOSION: String = "res://assets/audio/explosion.ogg"

# Sound player settings
const MAX_CONCURRENT_SOUNDS: int = 8
const SOUND_COOLDOWN_MS: int = 100  # Minimum gap between same sound plays

# Music player settings
const MUSIC_FADE_DURATION: float = 1.0  # seconds
const MUSIC_VOLUME: float = 0.5