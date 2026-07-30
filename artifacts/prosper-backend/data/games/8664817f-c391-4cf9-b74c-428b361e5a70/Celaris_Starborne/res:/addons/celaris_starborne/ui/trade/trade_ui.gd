extends CanvasLayer

@onready var main_frame = $MainFrame
@onready var offer_box = $MainFrame/OfferBox
@onready var accept_button = $MainFrame/Accept

var config: ConfigResource

func _ready():
	config = preload("res://addons/celaris_starborne/resources/Config.tres")
	main_frame.visible = false

func show_trade():
	main_frame.visible = true

func hide_trade():
	main_frame.visible = false

func setup_trade_items(items1: Dictionary, items2: Dictionary):
	offer_box.clear()
	for item_id in items1.keys():
		var label = Label.new()
		label.text = "%s x%d" % [item_id, items1[item_id]]
		offer_box.add_child(label)