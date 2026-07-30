extends CanvasLayer

@onready var health_label: Label = $TopBar/HealthContainer/HealthLabel
@onready var score_label: Label = $TopBar/ScoreContainer/ScoreLabel
@onready var level_label: Label = $TopBar/LevelContainer/LevelLabel
@onready var wave_label: Label = $TopBar/WaveContainer/WaveLabel

var player_node: Node2D = null

func _ready() -> void:
	_apply_design_spec()
	GameManager.score_updated.connect(_on_score_updated)
	GameManager.game_paused.connect(_on_game_paused)

func _apply_design_spec() -> void:
	var hud_bg := StyleBoxFlat.new()
	hud_bg.bg_color = Color("#2c3e5088") # HUD BG
	hud_bg.border_width_left = 2
	hud_bg.border_width_right = 2
	hud_bg.border_width_top = 2
	hud_bg.border_width_bottom = 2
	hud_bg.border_color = Color("#3498db") # Primary
	
	var panels = [$TopBar/HealthContainer, $TopBar/ScoreContainer, $TopBar/LevelContainer, $TopBar/WaveContainer]
	for panel in panels:
		panel.add_theme_stylebox_override("panel", hud_bg)
	
	var labels = [health_label, score_label, level_label, wave_label]
	for label in labels:
		label.add_theme_font_size_override("font_size", 18)
		label.add_theme_color_override("font_color", Color("#ecf0f1")) # HUD Text

func set_player_node(node: Node2D) -> void:
	player_node = node
	if player_node:
		player_node.damaged.connect(_on_player_damaged)

func _on_score_updated(new_score: int) -> void:
	score_label.text = "SCORE: " + str(new_score)

func _on_player_damaged(damage: float) -> void:
	pass # Handled in PlayerShip

func _on_game_paused(paused: bool) -> void:
	if paused:
		wave_label.text = "PAUSED"
	else:
		wave_label.text = "WAVE " + str(GameManager.current_wave)