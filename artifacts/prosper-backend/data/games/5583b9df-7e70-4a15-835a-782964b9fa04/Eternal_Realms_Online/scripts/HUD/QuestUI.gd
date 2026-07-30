extends CanvasLayer

@onready var quest_container: VBoxContainer = $MarginContainer/VBoxContainer/QuestContainer

const PRIMARY_COLOR := Color(0.588, 0.294, 0.0)

func _ready():
	pass

func draw_quests(player: Player):
	if player == null:
		return
	
	# Clear existing quests
	for child in quest_container.get_children():
		child.queue_free()
	
	var player_data = DataManager.get_player_data(player.get_instance_id())
	if player_data and player_data.Quests.size() > 0:
		for quest_id in player_data.Quests:
			var quest_label = Label.new()
			quest_label.text = "Quest: " + quest_id
			quest_label.add_theme_color_override("font_color", PRIMARY_COLOR)
			quest_container.add_child(quest_label)