extends CanvasLayer

@onready var score_label: Label = $ScoreLabel
@onready var lives_label: Label = $LivesLabel
@onready var level_label: Label = $LevelLabel

const MAX_SCORE: int = 9999
const MIN_LIVES: int = 0
const MAX_LIVES: int = 99
const MIN_LEVEL: int = 1
const MAX_LEVEL: int = 999

func _ready() -> void:
	# Initialize HUD with default values
	update_score(0)
	update_lives(3)
	update_level(1)

func update_score(new_score: int) -> void:
	new_score = clamp(new_score, 0, MAX_SCORE)
	score_label.text = "SCORE: %d" % new_score

func update_lives(new_lives: int) -> void:
	new_lives = clamp(new_lives, MIN_LIVES, MAX_LIVES)
	lives_label.text = "LIVES: %d" % new_lives

func update_level(new_level: int) -> void:
	new_level = clamp(new_level, MIN_LEVEL, MAX_LEVEL)
	level_label.text = "LEVEL: %d" % new_level

# Connect signals from player_controller and level_system
func connect_signals(player: Node, level_system: Node) -> void:
	if player.has_signal("score_changed"):
		player.score_changed.connect(_on_score_changed)
	if player.has_signal("lives_changed"):
		player.lives_changed.connect(_on_lives_changed)
	if level_system.has_signal("level_changed"):
		level_system.level_changed.connect(_on_level_changed)

func _on_score_changed(new_score: int) -> void:
	update_score(new_score)

func _on_lives_changed(new_lives: int) -> void:
	update_lives(new_lives)

func _on_level_changed(new_level: int) -> void:
	update_level(new_level)