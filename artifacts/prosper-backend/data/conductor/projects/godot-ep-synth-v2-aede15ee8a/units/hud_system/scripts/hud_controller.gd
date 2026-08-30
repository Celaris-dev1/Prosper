extends CanvasLayer

# HUD Controller - Manages all HUD elements for the game
# Handles score, health, wave number, and timer displays

@export var score_display_scene: PackedScene
@export var health_bar_scene: PackedScene
@export var wave_timer_display_scene: PackedScene

@onready var score_display: Node = $ScoreDisplay
@onready var health_bar: Node = $HealthBar
@onready var wave_timer_display: Node = $WaveTimerDisplay

var player_health: int = 100
var max_health: int = 100
var current_score: int = 0
var current_wave: int = 1
var time_remaining: float = 0.0
var is_visible: bool = true

func _ready():
    _setup_hud_elements()
    _validate_hud_elements()
    _apply_dynamic_scaling()
    _connect_signals()

func _setup_hud_elements():
    if score_display_scene:
        score_display = score_display_scene.instantiate()
        add_child(score_display)
        score_display.name = "ScoreDisplay"

    if health_bar_scene:
        health_bar = health_bar_scene.instantiate()
        add_child(health_bar)
        health_bar.name = "HealthBar"

    if wave_timer_display_scene:
        wave_timer_display = wave_timer_display_scene.instantiate()
        add_child(wave_timer_display)
        wave_timer_display.name = "WaveTimerDisplay"

func _validate_hud_elements():
    if not score_display:
        push_error("ScoreDisplay scene not loaded or instantiated")
    if not health_bar:
        push_error("HealthBar scene not loaded or instantiated")
    if not wave_timer_display:
        push_error("WaveTimerDisplay scene not loaded or instantiated")

func _apply_dynamic_scaling():
    var viewport_size = get_viewport_rect().size
    var scale_factor = min(viewport_size.x / 1920.0, viewport_size.y / 1080.0)
    scale = Vector2(scale_factor, scale_factor)

func _connect_signals():
    if score_display:
        score_display.connect("score_updated", Callable(self, "_on_score_updated"))
    if health_bar:
        health_bar.connect("health_updated", Callable(self, "_on_health_updated"))
    if wave_timer_display:
        wave_timer_display.connect("timer_updated", Callable(self, "_on_timer_updated"))

func _on_score_updated(new_score: int):
    current_score = new_score

func _on_health_updated(new_health: int):
    player_health = new_health

func _on_timer_updated(new_time: float, new_wave: int):
    time_remaining = new_time
    current_wave = new_wave

func update_hud(p_health: int, p_max_health: int, p_score: int, p_wave: int, p_time: float):
    player_health = p_health
    max_health = p_max_health
    current_score = p_score
    current_wave = p_wave
    time_remaining = p_time

    if health_bar:
        health_bar.set("current_health", player_health)
        health_bar.set("max_health", max_health)
    if score_display:
        score_display.set("score", current_score)
    if wave_timer_display:
        wave_timer_display.set("time_remaining", time_remaining)
        wave_timer_display.set("current_wave", current_wave)

func set_visibility(visible: bool):
    is_visible = visible
    visible = is_visible

func _notification(what):
    if what == NOTIFICATION_WM_SIZE_CHANGED:
        _apply_dynamic_scaling()