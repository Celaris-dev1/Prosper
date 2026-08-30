extends RefCounted

# Audio System Constants
# Centralized configuration for the audio system

# Volume levels (linear scale 0.0 - 1.0)
const MASTER_VOLUME: float = 0.8
const MUSIC_VOLUME: float = 0.7
const SFX_VOLUME: float = 0.9

# Ducking parameters
const DUCKING_THRESHOLD: float = 0.5
const DUCKING_REDUCTION: float = 0.3
const DUCKING_FADE_TIME: float = 0.2

# SFX limits
const MAX_SIMULTANEOUS_SFX: int = 3

# Default audio paths (relative to project root)
const DEFAULT_MUSIC_PATH: String = "res://assets/audio/music/theme.mp3"
const DEFAULT_SFX_SHOOT: String = "res://assets/audio/sfx/shoot.wav"
const DEFAULT_SFX_EXPLOSION: String = "res://assets/audio/sfx/explosion.wav"
const DEFAULT_SFX_PICKUP: String = "res://assets/audio/sfx/pickup.wav"

# Audio file extensions to validate
const VALID_AUDIO_EXTENSIONS: Array = ["mp3", "wav", "ogg", "flac"]