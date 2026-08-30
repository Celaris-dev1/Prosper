extends CanvasLayer

# HUD Controller - Manages all HUD elements and their visibility
@export var score_display: Label
@export var health_bar: Control
@export var wave_timer_display: Label

@onready var _score_display: ScoreDisplay = $ScoreDisplay
@onready var _health_bar: HealthBar = $HealthBar
@onready var _wave_timer_display: WaveTimerDisplay = $WaveTimerDisplay

var player_health: int = 100
var max_health: int = 100
var current_score: int = 0
var current_wave: int = 1
var time_remaining: float = 0.0

func _ready() -> void:
	# Initialize HUD elements
	_score_display.update_score(current_score)
	_health_bar.update_health(player_health, max_health)
	_wave_timer_display.update_timer(current_wave, time_remaining)
	_validate_hud_elements()

func update_score(new_score: int) -> void:
	current_score = new_score
	_score_display.update_score(new_score)

func update_health(new_health: int, new_max_health: int) -> void:
	player_health = new_health
	max_health = new_max_health
	_health_bar.update_health(new_health, new_max_health)

func update_wave(wave: int, timer: float) -> void:
	current_wave = wave
	time_remaining = timer
	_wave_timer_display.update_timer(wave, timer)

func _validate_hud_elements() -> void:
	# Validate all HUD elements are visible and properly configured
	if not _score_display.visible:
		_score_display.visible = true
		push_error("Score display was not visible - corrected")

	if not _health_bar.visible:
		_health_bar.visible = true
		push_error("Health bar was not visible - corrected")

	if not _wave_timer_display.visible:
		_wave_timer_display.visible = true
		push_error("Wave timer display was not visible - corrected")

func _on_screen_resized(new_size: Vector2) -> void:
	# Handle dynamic scaling on screen resize
	var scale_factor: float = min(new_size.x / 1920.0, new_size.y / 1080.0)
	_scale_hud_elements(scale_factor)

func _scale_hud_elements(scale_factor: float) -> void:
	# Scale all HUD elements proportionally
	_score_display.theme_override_font_sizes.font_size = 24 * scale_factor
	_health_bar.size.y = 20 * scale_factor
	_wave_timer_display.theme_override_font_sizes.font_size = 24 * scale_factor