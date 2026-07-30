extends CanvasLayer

@onready var health_bar: ProgressBar = $MarginContainer/VBoxContainer/HealthBar
@onready var xp_bar: ProgressBar = $MarginContainer/VBoxContainer/XPBar
@onready var level_label: Label = $MarginContainer/VBoxContainer/LevelLabel

const PRIMARY_COLOR := Color(0.588, 0.294, 0.0)

func _ready():
	health_bar.modulate = PRIMARY_COLOR
	xp_bar.modulate = PRIMARY_COLOR
	level_label.add_theme_color_override("font_color", PRIMARY_COLOR)

func update_stats(player: Player):
	if player == null:
		return
	
	var player_data = DataManager.get_player_data(player.get_instance_id())
	if player_data:
		health_bar.max_value = player_data.Level * 100
		health_bar.value = player_data.Level * 100
		xp_bar.max_value = Config.xp_table.get(player_data.Level, 100)
		xp_bar.value = player_data.XP
		level_label.text = "Level: " + str(player_data.Level)