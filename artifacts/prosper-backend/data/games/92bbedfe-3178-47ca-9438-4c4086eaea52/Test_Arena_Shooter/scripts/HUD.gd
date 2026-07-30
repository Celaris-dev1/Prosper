extends CanvasLayer

var screen_gui: Control
var health_bar: TextureProgressBar
var crosshair: TextureRect
var score_label: Label
var wave_label: Label

func _ready():
	screen_gui = $ScreenGUI
	create_hud_elements()

func create_hud_elements():
	# Health Bar
	health_bar = TextureProgressBar.new()
	health_bar.name = "HealthBar"
	health_bar.size = Vector2(200, 30)
	health_bar.position = Vector2(20, 20)
	health_bar.max_value = 100.0
	health_bar.value = 100.0
	health_bar.texture_progress = load("res://assets/hud_health_fill.png")
	health_bar.texture_empty = load("res://assets/hud_health_bg.png")
	health_bar.modulate = Color(0, 153, 204)
	health_bar.visible = true
	health_bar.parent = screen_gui
	
	# Crosshair
	crosshair = TextureRect.new()
	crosshair.name = "Crosshair"
	crosshair.size = Vector2(10, 10)
	crosshair.position = Vector2(640, 360)
	crosshair.color = Color(0, 255, 255)
	crosshair.visible = true
	crosshair.parent = screen_gui
	
	# Score Label
	score_label = Label.new()
	score_label.name = "ScoreLabel"
	score_label.text = "Score: 0"
	score_label.position = Vector2(20, 60)
	score_label.font_size = Config.HUD_FONT_SIZE
	score_label.modulate = Color.WHITE
	score_label.visible = true
	score_label.parent = screen_gui
	
	# Wave Label
	wave_label = Label.new()
	wave_label.name = "WaveLabel"
	wave_label.text = "Wave: 1"
	wave_label.position = Vector2(20, 90)
	wave_label.font_size = Config.HUD_FONT_SIZE
	wave_label.modulate = Color.WHITE
	wave_label.visible = true
	wave_label.parent = screen_gui

func update_score(score: int) -> void:
	score_label.text = "Score: %d" % score

func update_wave(wave: int) -> void:
	wave_label.text = "Wave: %d" % wave

func update_health(health: float) -> void:
	if health_bar:
		health_bar.value = health