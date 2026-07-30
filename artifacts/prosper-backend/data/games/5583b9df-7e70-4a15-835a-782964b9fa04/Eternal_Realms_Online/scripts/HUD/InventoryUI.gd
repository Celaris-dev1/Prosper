extends CanvasLayer

@onready var inventory_container: VBoxContainer = $MarginContainer/VBoxContainer/InventoryContainer
@onready var grid_container: GridContainer = $MarginContainer/VBoxContainer/GridContainer

const PRIMARY_COLOR := Color(0.588, 0.294, 0.0)

func _ready():
	grid_container.columns = 5
	grid_container.theme_override_constants/h_separation = 10
	grid_container.theme_override_constants/v_separation = 10

func draw_inventory(player: Player):
	if player == null:
		return
	
	# Clear existing items
	for child in grid_container.get_children():
		child.queue_free()
	
	var player_data = DataManager.get_player_data(player.get_instance_id())
	if player_data and player_data.Inventory.size() > 0:
		for item_id in player_data.Inventory:
			var item_button = _create_item_button(item_id)
			grid_container.add_child(item_button)

func _create_item_button(item_id: String) -> Button:
	var button = Button.new()
	button.text = item_id
	button.add_theme_color_override("font_color", PRIMARY_COLOR)
	button.pressed.connect(_on_item_selected.bind(item_id))
	return button

func _on_item_selected(item_id: String):
	print("Item selected: ", item_id)