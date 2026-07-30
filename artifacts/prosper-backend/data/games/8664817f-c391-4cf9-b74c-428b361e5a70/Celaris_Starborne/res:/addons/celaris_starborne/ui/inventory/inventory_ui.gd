extends CanvasLayer

@onready var main_frame = $MainFrame
@onready var grid = $MainFrame/Grid

var config: ConfigResource

func _ready():
	config = preload("res://addons/celaris_starborne/resources/Config.tres")
	main_frame.visible = false

func show_inventory():
	main_frame.visible = true

func hide_inventory():
	main_frame.visible = false

func populate_grid(items: Dictionary):
	grid.clear()
	for item_id in items.keys():
		var label = Label.new()
		label.text = "%s x%d" % [item_id, items[item_id]]
		label.position = Vector2(grid.get_child_count() % 5 * 100, floor(grid.get_child_count() / 5) * 50)
		grid.add_child(label)