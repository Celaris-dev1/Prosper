extends CanvasLayer

@onready var trade_container: VBoxContainer = $MarginContainer/VBoxContainer/TradeContainer

const PRIMARY_COLOR := Color(0.588, 0.294, 0.0)

func _ready():
	pass

func draw_trade(player: Player, trade_id: String):
	if player == null or trade_id.is_empty():
		return
	
	# Clear existing items
	for child in trade_container.get_children():
		child.queue_free()
	
	var trade_data = DataManager.get_trade_data(trade_id)
	if trade_data and trade_data.Items.size() > 0:
		for item_id in trade_data.Items:
			var item_label = Label.new()
			item_label.text = "Item: " + item_id
			item_label.add_theme_color_override("font_color", PRIMARY_COLOR)
			trade_container.add_child(item_label)