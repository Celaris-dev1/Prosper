extends RefCounted

# HUD Constants - Centralized configuration for the HUD system
class_name HUDConstants

# Font paths
const FONT_PATH: String = "res://assets/fonts/hud_font.ttf"
const FALLBACK_FONT_PATH: String = "res://assets/fonts/fallback.ttf"

# HUD Colors
const COLOR_PRIMARY: Color = Color(1.0, 1.0, 1.0)  # White
const COLOR_SECONDARY: Color = Color(0.8, 0.8, 0.8)  # Light Gray
const COLOR_ACCENT: Color = Color(0.0, 0.8, 1.0)  # Cyan
const COLOR_DANGER: Color = Color(1.0, 0.2, 0.2)  # Red
const COLOR_WARNING: Color = Color(1.0, 0.8, 0.0)  # Orange
const COLOR_SUCCESS: Color = Color(0.2, 1.0, 0.2)  # Green

# HUD Layout
const MARGIN: int = 20
const PADDING: int = 10
const CORNER_RADIUS: int = 5

# Font sizes
const FONT_SIZE_SMALL: int = 16
const FONT_SIZE_MEDIUM: int = 24
const FONT_SIZE_LARGE: int = 32
const FONT_SIZE_TITLE: int = 48

# Animation durations (in seconds)
const FADE_DURATION: float = 0.3
const SLIDE_DURATION: float = 0.5

# Z-index values
const Z_INDEX_BACKGROUND: int = 0
const Z_INDEX_CONTENT: int = 1
const Z_INDEX_OVERLAY: int = 2

# Signal names (for consistency)
const SIGNAL_SCORE_UPDATED: String = "score_updated"
const SIGNAL_WAVE_CHANGED: String = "wave_changed"
const SIGNAL_HEALTH_CHANGED: String = "health_changed"
const SIGNAL_BOSS_TIMER_UPDATED: String = "boss_timer_updated"
const SIGNAL_HUD_VISIBILITY_CHANGED: String = "hud_visibility_changed"