extends RefCounted

# Audio System Constants
# Centralized configuration for the audio system

# Volume ranges
const MIN_VOLUME_DB: float = -80.0
const MAX_VOLUME_DB: float = 0.0
const DEFAULT_VOLUME_DB: float = -10.0

# Audio bus names
const BUS_MASTER: String = "Master"
const BUS_MUSIC: String = "Music"
const BUS_SFX: String = "SFX"
const BUS_UI: String = "UI"

# Default audio settings
const DEFAULT_MUSIC_VOLUME: float = -15.0
const DEFAULT_SFX_VOLUME: float = -10.0
const DEFAULT_UI_VOLUME: float = -5.0

# Audio file extensions to check
const SUPPORTED_AUDIO_EXTENSIONS: Array = [".wav", ".ogg", ".mp3"]

# Maximum concurrent sounds per type
const MAX_CONCURRENT_SFX: int = 8
const MAX_CONCURRENT_EXPLOSIONS: int = 4
const MAX_CONCURRENT_UI: int = 2

# Fade durations (in seconds)
const FADE_IN_DURATION: float = 1.0
const FADE_OUT_DURATION: float = 1.0
const CROSSFADE_DURATION: float = 1.5

# Error messages
const ERR_AUDIO_FILE_NOT_FOUND: String = "Audio file not found: "
const ERR_INVALID_AUDIO_STREAM: String = "Invalid audio stream: "
const ERR_VOLUME_OUT_OF_RANGE: String = "Volume out of range. Must be between %s and %s dB"
const ERR_AUDIO_BUS_NOT_FOUND: String = "Audio bus not found: "