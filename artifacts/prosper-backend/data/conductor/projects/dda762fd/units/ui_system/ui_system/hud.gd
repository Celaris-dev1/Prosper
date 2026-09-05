extends CanvasLayer
## HUD for displaying score and lives during gameplay.

@onready var score_label: Label = $ScoreLabel
@onready var lives_label: Label = $LivesLabel

func _ready() -> void:
	hide_hud()

func set_score(value: int) -> void:
	score_label.text = "Score: %d" % value

func set_lives(value: int) -> void:
	lives_label.text = "Lives: %d" % value

func show_hud() -> void:
	visible = true

func hide_hud() -> void:
	visible = false