extends CanvasLayer
class_name HUD

@onready var health_bar: ProgressBar = $HealthBarContainer/ProgressBar
@onready var score_label: Label = $ScoreLabel
@onready var wave_label: Label = $WaveLabel
@onready var ammo_label: Label = $AmmoLabel

func _ready() -> void:
	GameManager.score_changed.connect(_on_score_changed)
	GameManager.wave_started.connect(_on_wave_started)
	# Player health signal needs to be connected from Player scene usually, 
	# but we can listen to GameManager if we expose it or connect directly in Main
	# For this scaffold, we assume Player connects to HUD or GameManager broadcasts HP
	# Here we simulate connection logic
	_connect_signals()

func _connect_signals() -> void:
	# Ideally connect to player instance in Main
	pass

func _on_score_changed(new_score: int) -> void:
	score_label.text = "SCORE: %d" % new_score

func _on_wave_started(wave_num: int) -> void:
	wave_label.text = "WAVE: %d" % wave_num

func update_health(current: int, max_val: int) -> void:
	health_bar.value = current
	health_bar.max_value = max_val

func update_ammo(ammo: int) -> void:
	ammo_label.text = "AMMO: %d" % ammo