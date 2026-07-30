extends CanvasLayer

@onready var party_container: VBoxContainer = $MarginContainer/VBoxContainer/PartyContainer

const PRIMARY_COLOR := Color(0.588, 0.294, 0.0)

func _ready():
	pass

func draw_party(player: Player):
	if player == null:
		return
	
	# Clear existing members
	for child in party_container.get_children():
		child.queue_free()
	
	var party_id = str(player.get_instance_id())
	var party_data = DataManager.get_party_data(party_id)
	if party_data and party_data.Players.size() > 0:
		for member_id in party_data.Players:
			var member_label = Label.new()
			member_label.text = "Member: " + str(member_id)
			member_label.add_theme_color_override("font_color", PRIMARY_COLOR)
			party_container.add_child(member_label)