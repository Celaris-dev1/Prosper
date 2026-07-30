extends CanvasLayer

const COLOR_PRIMARY = Color("#C9A84C")
const COLOR_SECONDARY = Color("#7B2D8B")
const COLOR_BACKGROUND = Color("#1A0F0A")
const COLOR_SURFACE = Color("#2D1F15")
const COLOR_TEXT = Color("#F5E6D3")
const COLOR_HUD_BG = Color("#1A0F0A99")
const COLOR_HUD_TEXT = Color("#C9A84C")

@onready var hp_bar: ProgressBar = $TopLeft/StatsContainer/HPBar
@onready var mp_bar: ProgressBar = $TopLeft/StatsContainer/MPBar
@onready var xp_bar: ProgressBar = $TopRight/XPBar
@onready var level_label: Label = $TopRight/LevelInfo
@onready var quest_label: Label = $TopCenter
@onready var hotbar_container: HBoxContainer = $BottomCenter

func _ready() -> void:
	GameManager.player_stats_changed.connect(update_stats)
	GameManager.quest_started.connect(update_quest)
	GameManager.quest_completed.connect(update_quest)
	update_stats(GameManager.player_stats)

func update_stats(stats: Dictionary) -> void:
	hp_bar.max_value = stats.get("max_hp", 100)
	hp_bar.value = stats.get("hp", 100)
	mp_bar.max_value = stats.get("max_mp", 50)
	mp_bar.value = stats.get("mp", 50)
	xp_bar.max_value = stats.get("max_xp", 100)
	xp_bar.value = stats.get("xp", 0)
	level_label.text = "LVL %d" % stats.get("level", 1)

func update_quest(quest_id: String) -> void:
	var quest = GameManager.active_quest
	if quest:
		quest_label.text = quest.title
	else:
		quest_label.text = "No Active Quest"

func _process(_delta: float) -> void:
	_update_hotbar()

func _update_hotbar() -> void:
	# Placeholder for dynamic hotbar population
	pass