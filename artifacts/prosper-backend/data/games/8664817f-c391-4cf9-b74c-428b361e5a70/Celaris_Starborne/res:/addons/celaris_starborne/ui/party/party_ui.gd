extends CanvasLayer

@onready var main_frame = $MainFrame
@onready var member_list = $MainFrame/MemberList

var config: ConfigResource

func _ready():
	config = preload("res://addons/celaris_starborne/resources/Config.tres")

func update_member_list(members: Array[Dictionary]):
	member_list.clear()
	for member in members:
		var label = Label.new()
		label.text = "%s (%.0f%% HP)" % [member.name, member.health_percent]
		member_list.add_child(label)