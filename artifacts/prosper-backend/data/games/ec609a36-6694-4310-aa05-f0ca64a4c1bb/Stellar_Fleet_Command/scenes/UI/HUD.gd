extends CanvasLayer

@onready var health_label: Label = $TopBar/HealthContainer/HealthLabel
@onready var score_label: Label = $TopBar/ScoreContainer/ScoreLabel
@onready var wave_label: Label = $TopBar/WaveContainer/WaveLabel

# Design Spec Colors
const COLOR_PRIMARY := Color(0.2039, 0.5961, 0.8588)
const COLOR_SECONDARY := Color(0.9451, 0.7686, 0.0588)
const COLOR_BACKGROUND := Color(0.1725, 0.2431, 0.3137)
const COLOR_TEXT := Color(0.9255, 0.9412, 0.9451)
const COLOR_MUTED := Color(0.7373, 0.7647, 0.7804)
const COLOR_DANGER := Color(0.9059, 0.2980, 0.2353)
const COLOR_SUCCESS := Color(0.1804, 0.8275, 0.4431)

func _ready() -> void:
	GameManager.score_updated.connect(_on_score_updated)
	GameManager.wave_started.connect(_on_wave_started)
	
	# Apply Design Spec Styles
	$TopBar/HealthContainer.add_theme_stylebox_override("normal", StyleBoxFlat.new())
	$TopBar/HealthContainer.get_theme_stylebox("normal").bg_color = Color(0.1725, 0.2431, 0.3137, 0.53)
	$TopBar/ScoreContainer.add_theme_stylebox_override("normal", StyleBoxFlat.new())
	$TopBar/ScoreContainer.get_theme_stylebox("normal").bg_color = Color(0.1725, 0.2431, 0.3137, 0.53)
	$TopBar/WaveContainer.add_theme_stylebox_override("normal", StyleBoxFlat.new())
	$TopBar/WaveContainer.get_theme_stylebox("normal").bg_color = Color(0.1725, 0.2431, 0.3137, 0.53)
	$BottomBar.add_theme_stylebox_override("normal", StyleBoxFlat.new())
	$BottomBar.get_theme_stylebox("normal").bg_color = Color(0.1725, 0.2431, 0.3137, 0.53)
	
	update_all()

func update_all() -> void:
	_on_score_updated(GameManager.current_score)
	_on_wave_started(GameManager.current_wave)

func update_wave(wave_num: int) -> void:
	wave_label.text = "WAVE: %d" % wave_num
	wave_label.add_theme_color_override("font_color", COLOR_SECONDARY)

func _on_score_updated(new_score: int) -> void:
	score_label.text = "SCORE: %d" % new_score
	score_label.add_theme_color_override("font_color", COLOR_TEXT)