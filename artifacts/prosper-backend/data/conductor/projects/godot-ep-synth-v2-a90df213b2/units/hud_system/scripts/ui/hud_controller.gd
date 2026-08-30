extends Node

# HUD Controller - Manages all HUD elements and their updates
# Validates node references and handles edge cases for UI updates

@export var score_display: Label
@export var wave_display: Label
@export var health_bar: Control
@export var health_bar_fg: TextureRect
@export var boss_timer: Label

@onready var _score_display: Label = $ScoreDisplay
@onready var _wave_display: Label = $WaveDisplay
@onready var _health_bar: Control = $HealthBar
@onready var _health_bar_fg: TextureRect = $HealthBar/HealthBarFG
@onready var _boss_timer: Label = $BossTimer

var _max_health: float = 100.0
var _current_health: float = 100.0
var _boss_active: bool = false
var _boss_time_remaining: float = 0.0

func _ready() -> void:
	_validate_hud_nodes()
	_on_hud_ready()
	_update_health_bar()

func _validate_hud_nodes() -> void:
	# Validate all HUD node references to prevent null errors
	if _score_display == null:
		printerr("HUD Error: ScoreDisplay node not found")
		_score_display = Label.new()
		add_child(_score_display)
	if _wave_display == null:
		printerr("HUD Error: WaveDisplay node not found")
		_wave_display = Label.new()
		add_child(_wave_display)
	if _health_bar == null or _health_bar_fg == null:
		printerr("HUD Error: HealthBar nodes not properly configured")
		if _health_bar == null:
			_health_bar = Control.new()
			add_child(_health_bar)
		if _health_bar_fg == null:
			_health_bar_fg = TextureRect.new()
			_health_bar.add_child(_health_bar_fg)
	if _boss_timer == null:
		printerr("HUD Error: BossTimer node not found")
		_boss_timer = Label.new()
		add_child(_boss_timer)

	# Apply exported references if they exist
	if score_display != null:
		_score_display = score_display
	if wave_display != null:
		_wave_display = wave_display
	if health_bar != null:
		_health_bar = health_bar
	if health_bar_fg != null:
		_health_bar_fg = health_bar_fg
	if boss_timer != null:
		_boss_timer = boss_timer

func _on_hud_ready() -> void:
	# Initialize HUD with default values
	update_score(0)
	update_wave(1)
	update_health(100.0, 100.0)
	hide_boss_timer()

func update_score(new_score: int) -> void:
	if _score_display == null:
		return
	_score_display.text = str(new_score)

func update_wave(new_wave: int) -> void:
	if _wave_display == null:
		return
	_wave_display.text = "Wave: %d" % new_wave

func update_health(new_health: float, max_health: float) -> void:
	_current_health = clamp(new_health, 0.0, max_health)
	_max_health = max_health
	_update_health_bar()

func _update_health_bar() -> void:
	if _health_bar == null or _health_bar_fg == null:
		return

	var health_ratio: float = _current_health / _max_health if _max_health > 0.0 else 0.0
	health_ratio = clamp(health_ratio, 0.0, 1.0)

	# Update health bar width based on health ratio
	var bar_width: float = _health_bar.get_theme_constant("minimum_width")
	_health_bar_fg.size.x = bar_width * health_ratio

	# Change color based on health percentage
	if health_ratio > 0.5:
		_health_bar_fg.modulate = Color(0, 1, 0, 1)  # Green
	elif health_ratio > 0.25:
		_health_bar_fg.modulate = Color(1, 1, 0, 1)  # Yellow
	else:
		_health_bar_fg.modulate = Color(1, 0, 0, 1)  # Red

func show_boss_timer(time_remaining: float) -> void:
	_boss_active = true
	_boss_time_remaining = time_remaining
	if _boss_timer == null:
		return
	_boss_timer.visible = true
	_update_boss_timer_display()

func update_boss_timer(time_remaining: float) -> void:
	_boss_time_remaining = time_remaining
	_update_boss_timer_display()

func hide_boss_timer() -> void:
	_boss_active = false
	if _boss_timer == null:
		return
	_boss_timer.visible = false

func _update_boss_timer_display() -> void:
	if _boss_timer == null or not _boss_active:
		return
	var minutes: int = int(_boss_time_remaining) / 60
	var seconds: int = int(_boss_time_remaining) % 60
	_boss_timer.text = "Boss: %02d:%02d" % [minutes, seconds]

func _process(delta: float) -> void:
	if _boss_active and _boss_timer != null:
		_boss_time_remaining -= delta
		_boss_time_remaining = max(_boss_time_remaining, 0.0)
		_update_boss_timer_display()