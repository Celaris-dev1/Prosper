extends CanvasLayer
class_name HUD

# HUD - Main HUD rendering class
# Displays score, wave number, health, and boss timer

@export var hud_updater: HUDUpdater
@onready var score_label: Label = $ScoreLabel
@onready var wave_label: Label = $WaveLabel
@onready var health_label: Label = $HealthLabel
@onready var timer_label: Label = $TimerLabel
@onready var health_bar: ProgressBar = $HealthBar
@onready var boss_timer_bar: ProgressBar = $BossTimerBar
@onready var hud_container: Control = $HUDContainer

var current_score: int = 0
var current_wave: int = 0
var current_health: int = 100
var max_health: int = 100
var boss_timer_remaining: float = 0.0
var is_boss_timer_active: bool = false
var is_visible: bool = true

func _ready() -> void:
	_setup_hud_updater()
	_apply_theme()
	_update_all_display()

func _setup_hud_updater() -> void:
	if hud_updater:
		hud_updater.score_updated.connect(_on_score_updated)
		hud_updater.wave_updated.connect(_on_wave_updated)
		hud_updater.health_updated.connect(_on_health_updated)
		hud_updater.boss_timer_updated.connect(_on_boss_timer_updated)
		hud_updater.hud_visibility_toggled.connect(_on_visibility_toggled)

func _apply_theme() -> void:
	# Load font with fallback
	var font: Font
	var font_data = load(HUDConstants.HUD_FONT_PATH)
	if font_data:
		font = FontFile.new()
		font.data = font_data
	else:
		font = get_theme_font("font", "Font")
		if font == null:
			font = get_font("font")  # Fallback to default

	# Apply font to all labels
	for label in [score_label, wave_label, health_label, timer_label]:
		label.add_theme_font_override("font", font)
		label.add_theme_color_override("font_color", HUDConstants.COLOR_SCORE)
		label.add_theme_color_override("font_outline_color", Color.BLACK)
		label.add_theme_int_override("font_outline_size", 1)

	# Apply colors to progress bars
	health_bar.add_theme_color_override("fill_color", HUDConstants.COLOR_HEALTH)
	boss_timer_bar.add_theme_color_override("fill_color", HUDConstants.COLOR_BOSS_TIMER)

func _on_score_updated(new_score: int) -> void:
	current_score = new_score
	score_label.text = "SCORE: %d" % new_score

func _on_wave_updated(new_wave: int) -> void:
	current_wave = new_wave
	wave_label.text = "WAVE: %d" % new_wave

func _on_health_updated(new_health: int, new_max_health: int) -> void:
	current_health = new_health
	max_health = new_max_health
	health_label.text = "HEALTH: %d/%d" % [new_health, new_max_health]
	health_bar.max_value = new_max_health
	health_bar.value = new_health

	# Change health bar color if low
	if new_health <= max_health * 0.3:
		health_bar.add_theme_color_override("fill_color", HUDConstants.COLOR_HEALTH_LOW)
	else:
		health_bar.add_theme_color_override("fill_color", HUDConstants.COLOR_HEALTH)

func _on_boss_timer_updated(remaining_time: float, is_active: bool) -> void:
	boss_timer_remaining = remaining_time
	is_boss_timer_active = is_active

	if is_active:
		var minutes = int(remaining_time) / 60
		var seconds = int(remaining_time) % 60
		timer_label.text = "BOSS: %02d:%02d" % [minutes, seconds]
		boss_timer_bar.max_value = 1.0
		boss_timer_bar.value = remaining_time
		boss_timer_bar.visible = true
		timer_label.visible = true
	else:
		boss_timer_bar.visible = false
		timer_label.visible = false

func _on_visibility_toggled(is_visible: bool) -> void:
	self.is_visible = is_visible
	hud_container.visible = is_visible

func _update_all_display() -> void:
	_on_score_updated(current_score)
	_on_wave_updated(current_wave)
	_on_health_updated(current_health, max_health)
	_on_boss_timer_updated(boss_timer_remaining, is_boss_timer_active)

func _process(delta: float) -> void:
	if is_boss_timer_active and boss_timer_bar.visible:
		boss_timer_remaining -= delta
		if boss_timer_remaining <= 0:
			boss_timer_remaining = 0
			is_boss_timer_active = false
		_on_boss_timer_updated(boss_timer_remaining, is_boss_timer_active)